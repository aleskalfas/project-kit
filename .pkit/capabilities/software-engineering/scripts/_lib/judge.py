"""One bundle's part of the floor's check: the files it checks on each side, its two runs, and
what is judged of its answers ([software-engineering:DEC-005-floor-of-checks] points 4 to 10).

- **The plan** (`plan`): the touched files it covers at the head, less those an exclusion
  of the whole bundle leaves out; and at the base, the files those were and the touched
  files the change removed or changed. A change to a file of its environment touches every
  file it covers, on both sides.
- **The runs** (`run_plan`): the head's files in the head's tree, and the base's in the
  base's copy under the head's environment, each under the bundle's bound or the project's
  longer one. An exclusion from one tool drops that tool's findings, measures and forms on
  its paths, on both sides. A bundle's copy findings take their standing block by block,
  from `_lib.copy_step`, which may ask a capability's bundle more of the base
  ([software-engineering:DEC-012-copy-findings-by-origin]).
- **The judgement**: the findings and sizes against the base (`_lib.compare`); each form
  of suppression reported; each tool's settings in force against the bundle's. A
  configuration that does not extend the bundle's settings fails with the line to add
  (point 6). Each other shortfall, a rule turned off or a number raised, is a loosening,
  reported with its reason, and without one fails where the change made it so (point 8).
  What the base had, the check reads from the base's own settings: under the one
  environment where the change touches no file of it, else from a third run, on a copy of
  the base as it was. That run also gives the base's findings on the files of the
  environment, such as a key of the project's settings that names nothing, which the base's
  copy under the head's environment would find as the head does.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib import bundles as bundles_mod
from _lib import change, compare, contract, copy_step, floor_file, installed, patterns
from _lib import report as rep
from _lib.contract import Sides
from _lib.origins import Origins
from _lib.workspace import Workspace

#: Where a reason goes, as the check's messages name it.
FLOOR_FILE = floor_file.PATH


@dataclass(frozen=True)
class Floors:
    """The floor's project file at the head and at the base."""

    head: floor_file.Floor
    base: floor_file.Floor


@dataclass
class Plan:
    """What the check does with one bundle."""

    bundle: bundles_mod.Bundle
    files: list[str]
    base_files: list[str]
    environment_touched: bool
    excluded: list[tuple[str, floor_file.Exclusion]] = field(default_factory=list)
    tool_exclusions: list[floor_file.Exclusion] = field(default_factory=list)
    run: rep.BundleRun = field(init=False)

    def __post_init__(self) -> None:
        self.run = rep.BundleRun(
            self.bundle.id, self.bundle.origin, list(self.files), base_files=list(self.base_files)
        )

    @property
    def runs(self) -> bool:
        """Whether the bundle runs: it has a file to check at the head."""
        return bool(self.files)


def plan(
    bundle: bundles_mod.Bundle,
    touched: Sequence[change.Touched],
    at_head: Sequence[str],
    at_base: Sequence[str],
    floor: floor_file.Floor,
) -> Plan:
    """The files `bundle` checks on each side (module docstring)."""
    covers = bundle.covers
    whole = [e for e in floor.exclusions if e.bundle == bundle.id and e.tool is None]
    environment_touched = any(patterns.matches_any(t.path, bundle.environment) for t in touched)
    if environment_touched:
        head_files = [p for p in at_head if patterns.matches_any(p, covers)]
        base_files = [p for p in at_base if patterns.matches_any(p, covers)]
    else:
        present, before = set(at_head), set(at_base)
        head_files = [
            t.path
            for t in touched
            if not t.deleted and t.path in present and patterns.matches_any(t.path, covers)
        ]
        base_files = sorted(
            {
                path
                for t in touched
                for path in ((t.origin,) if t.status in ("R", "C") else (t.path,))
                if path and path in before and patterns.matches_any(path, covers)
            }
        )
    by_tool = [e for e in floor.exclusions if e.bundle == bundle.id and e.tool is not None]
    touched_paths = {t.path for t in touched}
    excluded = [(p, e) for p in head_files for e in whole if patterns.matches_any(p, e.paths)]
    left_out = {p for p, _ in excluded}
    excluded.extend(
        (p, e)
        for p in head_files
        if p not in left_out
        for e in by_tool
        if patterns.matches_any(p, e.paths)
    )
    return Plan(
        bundle,
        [p for p in head_files if p not in left_out],
        [p for p in base_files if not any(patterns.matches_any(p, e.paths) for e in whole)],
        environment_touched,
        excluded=[(p, e) for p, e in excluded if p in touched_paths],
        tool_exclusions=by_tool,
    )


def read_from_copies(plans: Iterable[Plan], held: Iterable[str]) -> frozenset[str]:
    """The paths the check reads from the copies, of those either side holds: the files of
    each plan, whose lines are traced whether or not its bundle runs; and for a bundle that
    runs, the files of its environment, and every file it covers where one of its tools reads
    the whole program."""
    given: set[str] = set()
    named: set[str] = set()
    for plan in plans:
        given.update(plan.files, plan.base_files)
        if not plan.runs:
            continue
        named.update(plan.bundle.environment)
        if any(tool.get("reads") == "program" for tool in plan.bundle.tools):
            named.update(plan.bundle.covers)
    return frozenset(given.union(path for path in held if patterns.matches_any(path, named)))


def report_excluded(report: rep.Report, plan: Plan) -> None:
    """Each touched file an exclusion leaves out of the bundle, or out of one of its tools,
    reported as excluded, never as checked."""
    for path, exclusion in plan.excluded:
        whom = f"the tool {exclusion.tool}" if exclusion.tool else "the bundle"
        report.findings.append(
            rep.Finding(
                rep.REPORTED,
                rep.EXCLUDED,
                f"excluded from {whom}, so it did not check it: {exclusion.reason or 'no reason'}",
                bundle=plan.bundle.id,
                tool=exclusion.tool,
                file=path,
            )
        )


def report_floor_file(
    report: rep.Report, floors: Floors, installed: Iterable[bundles_mod.Bundle]
) -> None:
    """Each exclusion and bound of the floor's project file for an installed bundle, with
    its reason. An exclusion with none fails where the base gave it one, or did not have it
    (DEC-005 point 8)."""
    ids = {bundle.id for bundle in installed}
    for exclusion in floors.head.exclusions:
        if exclusion.bundle not in ids:
            continue
        what = ", ".join(exclusion.paths)
        whom = f"the tool {exclusion.tool}" if exclusion.tool else "every tool"
        if exclusion.reason is not None:
            report.findings.append(
                rep.Finding(
                    rep.REPORTED,
                    rep.EXCLUSION,
                    f"{what} left out of {whom}: {exclusion.reason}",
                    bundle=exclusion.bundle,
                    tool=exclusion.tool,
                )
            )
            continue
        before = floors.base.exclusion(exclusion.key)
        carried = before is not None and before.reason is None
        report.findings.append(_unreasoned(exclusion.bundle, exclusion.tool, what, whom, carried))
    for bound in floors.head.bounds:
        if bound.bundle in ids:
            why = f": {bound.reason}" if bound.reason else ""
            report.findings.append(
                rep.Finding(
                    rep.REPORTED,
                    rep.BOUND,
                    f"one call of the bundle's command may run {bound.seconds:g} s{why}",
                    bundle=bound.bundle,
                )
            )


def _unreasoned(bundle: str, tool: str | None, what: str, whom: str, carried: bool) -> rep.Finding:
    if carried:
        return rep.Finding(
            rep.REPORTED,
            rep.EXCLUSION,
            f"{what} left out of {whom}, with no reason, as at the base; give it one in "
            f"{FLOOR_FILE}",
            bundle=bundle,
            tool=tool,
        )
    return rep.Finding(
        rep.NEW,
        rep.NO_REASON,
        f"{what} left out of {whom} with no reason: give it one in {FLOOR_FILE}",
        bundle=bundle,
        tool=tool,
    )


def report_unlinked(report: rep.Report, plan: Plan, found: installed.Installed) -> None:
    """Each installed folder or package that no copy links to, of those the bundle's entry
    asks for: its tools would read the copy without it, so it fails."""
    for unlinked in found.unlinked:
        if unlinked.folder == plan.bundle.packages_folder:
            report.findings.append(
                rep.Finding(
                    rep.NEW,
                    rep.UNLINKED,
                    f"it leads to {unlinked.leads_to}, which no copy of a commit links to, so "
                    f"the base is checked without it: install the packages themselves there",
                    bundle=plan.bundle.id,
                    file=unlinked.path,
                )
            )


# --- the runs -------------------------------------------------------------------------------


def _call(
    plan: Plan,
    side: str,
    tree: Path,
    files: list[str],
    sides: Sides,
    bound: float | None,
    *,
    exceptions_reported: bool = False,
) -> contract.Answer | str:
    return bundles_mod.call(
        plan.bundle,
        sides.request(side, tree, files),
        bound,
        exceptions_reported=exceptions_reported,
    )


def _excluded_from(plan: Plan, tool: Any, path: Any) -> bool:
    return any(e.leaves_out(tool, str(path)) for e in plan.tool_exclusions)


def _kept(plan: Plan, entries: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [e for e in entries if not _excluded_from(plan, e.get("tool"), e.get("file"))]


def run_plan(
    report: rep.Report,
    plan: Plan,
    sides: Sides,
    traced: Origins,
    floors: Floors,
    workspace: Workspace,
    base_commit: str,
    copying: copy_step.Context,
) -> None:
    """Run the bundle on both sides, and judge what the change added."""
    bundle = plan.bundle
    bound = floors.head.bound_of(bundle.id)
    plan.run.ran = True
    head = _call(plan, "head", sides.head_tree, plan.files, sides, bound, exceptions_reported=True)
    if isinstance(head, str):
        report.findings.append(rep.no_answer(bundle.id, head, "at the head"))
        return
    plan.run.environment = head.environment
    base = _call(plan, "base", sides.base_tree, plan.base_files, sides, bound)
    if isinstance(base, str):
        report.findings.append(rep.no_answer(bundle.id, base, "at the base"))
        base = contract.Answer([])
    unreasoned = {
        key: files
        for key, files in loosenings(bundle.id, head).items()
        if _reason(floors.head, key) is None
    }
    reach = {path for files in unreasoned.values() for path in files}
    base_own = BaseOwn(plan, sides, workspace, base_commit, bound, reach)
    head_findings = [rep.from_bundle(bundle.id, f) for f in _kept(plan, head.findings)]
    base_findings = _base_findings(
        plan, _held_by(plan, sides.base_tree, base), head_findings, base_own
    )
    report.findings.extend(
        compare.findings(head_findings, base_findings, traced, bundle.whole_file_rules)
    )
    report.findings.extend(
        copy_step.findings(copying, bundle, plan.base_files, bound, floors.head, head, base)
    )
    report.findings.extend(
        compare.sizes(
            compare.measured(bundle.id, _kept(plan, head.measures)),
            compare.measured(bundle.id, _kept(plan, base.measures)),
            traced,
        )
    )
    _report_forms(report, bundle.id, _kept(plan, head.exceptions))
    _report_missing(report, bundle.id, head)
    loosened = _short_of_the_bundle(report, bundle, head)
    before = _base_loosenings(plan, loosened, base_own) if unreasoned else set()
    _report_loosenings(report, loosened, floors, before)


@dataclass
class BaseOwn:
    """The bundle's run on a copy of the base as it was, under the base's own files of its
    environment: made once, where the change touches a file of it and the judgement needs
    what the base's own settings made. A tool may give its settings in force for the files
    it is given alone, such as a rule turned off for some folders, so the run reads each of
    the base's files that `reach` names: those the head's loosenings with no reason reach.
    Where it names none, it reads one of the base's files, or one file the bundle covers."""

    plan: Plan
    sides: Sides
    workspace: Workspace
    base_commit: str
    bound: float | None
    reach: set[str] = field(default_factory=set[str])
    _answer: contract.Answer | None = field(default=None, init=False)
    _ran: bool = field(default=False, init=False)

    @property
    def tree(self) -> Path:
        return self.workspace.folder / "base-own"

    def answer(self) -> contract.Answer | None:
        """The run's answer, or None where the command gave none."""
        if not self._ran:
            self._ran = True
            tree = self.tree
            if not tree.is_dir():
                self.workspace.copy_of(self.sides.root, self.base_commit, tree.name)
                self.sides.installed.lay(tree, base=True)
            files = (
                [p for p in self.plan.base_files if p in self.reach]
                or self.plan.base_files[:1]
                or _one_covered(tree, self.plan.bundle)
            )
            answer = _call(self.plan, "base", tree, files, self.sides, self.bound)
            self._answer = None if isinstance(answer, str) else answer
        return self._answer


def _held_by(plan: Plan, tree: Path, answer: contract.Answer) -> list[rep.Finding]:
    """The findings of a run on the base, on the files `tree` holds: a file the base does
    not hold had no finding there, whatever a command printed."""
    return [
        rep.from_bundle(plan.bundle.id, f)
        for f in _kept(plan, answer.findings)
        if (tree / str(f["file"])).is_file()
    ]


def _base_findings(
    plan: Plan,
    base: list[rep.Finding],
    head: Sequence[rep.Finding],
    base_own: BaseOwn,
) -> list[rep.Finding]:
    """The base's findings to compare with the head's. Where the change touches a file of
    the bundle's environment, the base's copy holds the head's files of it, so a finding on
    one of them, such as a key of the project's settings that names nothing, would be found
    at both sides and held. Those are read from the base as it was instead; where that run
    gives no answer, the base had none, so the head's are new."""
    if not plan.environment_touched or not any(_on_environment(plan, f) for f in head):
        return base
    answer = base_own.answer()
    own = _held_by(plan, base_own.tree, answer) if answer is not None else []
    return [f for f in base if not _on_environment(plan, f)] + [
        f for f in own if _on_environment(plan, f)
    ]


def _on_environment(plan: Plan, finding: rep.Finding) -> bool:
    return finding.file is not None and patterns.matches_any(finding.file, plan.bundle.environment)


def _reason(floor: floor_file.Floor, key: Key) -> str | None:
    entry = floor.reason_for(key)
    return entry.reason if entry is not None else None


def _report_forms(report: rep.Report, bundle: str, forms: Iterable[Mapping[str, Any]]) -> None:
    """Each form of suppression the head's answer lists, with its reason: those its files
    to check hold, and the form excepting each excepted copy, in whatever file it lies."""
    for form in forms:
        names = ", ".join(str(n) for n in form.get("names") or [])
        written = f"`# {form['form']}{f': {names}' if names else ''}`"
        reason = form.get("reason")
        report.findings.append(
            rep.Finding(
                rep.REPORTED,
                rep.LOOSENING if form.get("kind") == rep.LOOSENING else rep.EXCEPTION,
                f"{written}: {reason}" if reason else f"{written}, with no reason",
                bundle=bundle,
                tool=str(form["tool"]),
                file=str(form["file"]),
                line=form.get("line") if isinstance(form.get("line"), int) else None,
            )
        )


def _report_missing(report: rep.Report, bundle: str, answer: contract.Answer) -> None:
    for missing in answer.missing:
        report.findings.append(
            rep.Finding(
                rep.NEW,
                rep.MISSING_TOOL,
                f"{missing['tool']} cannot be run in the project's environment: "
                f"{missing['install']}",
                bundle=bundle,
                tool=str(missing["tool"]),
            )
        )


#: A loosening's key: its bundle, its tool and the setting it changes.
Key = tuple[str, str, str]


def loosenings(bundle: str, answer: contract.Answer) -> dict[Key, list[str]]:
    """Each loosening the settings in force make, with the files it reaches: a rule of the
    bundle's not in force, where the configuration extends the bundle's settings, and a
    number higher than the bundle's."""
    own = {str(s["tool"]): set(s["rules"]) for s in answer.bundle_settings}
    found: dict[Key, list[str]] = {}
    for settings in answer.settings:
        if settings.get("extends") is False:
            continue
        tool = str(settings["tool"])
        for rule in sorted(own.get(tool, set()) - set(settings["rules"])):
            found.setdefault((bundle, tool, rule), []).extend(str(f) for f in settings["files"])
    for number in answer.numbers:
        if number["value"] > number["bundle"]:
            where = number.get("configuration")
            found.setdefault((bundle, str(number["tool"]), str(number["measure"])), []).extend(
                [str(where)] if where else []
            )
    return found


def _short_of_the_bundle(
    report: rep.Report, bundle: bundles_mod.Bundle, answer: contract.Answer
) -> dict[Key, list[str]]:
    """Fail each file whose configuration does not extend the bundle's settings, with the
    line that extends them (DEC-005 point 6), and give the loosenings of the rest."""
    own = {str(s["tool"]): set(s["rules"]) for s in answer.bundle_settings}
    for settings in answer.settings:
        if settings.get("extends") is not False:
            continue
        tool = str(settings["tool"])
        short = sorted(own.get(tool, set()) - set(settings["rules"]))
        line = _line_of(bundle, tool)
        named = ", ".join(short[:5]) + (f" and {len(short) - 5} more" if len(short) > 5 else "")
        read = settings.get("configuration")
        where = f"the configuration {read}" if read else "no configuration"
        lacks = f", and leave out {len(short)} of its rules: {named}" if short else ""
        for path in settings["files"]:
            report.findings.append(
                rep.Finding(
                    rep.NEW,
                    rep.SETTINGS,
                    f"the settings in force, from {where}, do not extend the bundle's"
                    f"{lacks}; add the line that extends them below",
                    bundle=bundle.id,
                    tool=tool,
                    file=str(path),
                )
            )
        if line is not None:
            report.add_line(line)
    return loosenings(bundle.id, answer)


def _line_of(bundle: bundles_mod.Bundle, tool: str) -> rep.Line | None:
    declared = bundle.tool(tool)
    line: Any = declared.get("line") if declared is not None else None
    if not isinstance(line, Mapping):
        return None
    return rep.Line(bundle.id, tool, str(line.get("text", "")), str(line.get("place", "")))


def _base_loosenings(plan: Plan, loosened: Mapping[Key, list[str]], base_own: BaseOwn) -> set[Key]:
    """The loosenings the base's own settings made. Where the change touches no file of the
    bundle's environment, the base's are the head's; else the run on the base as it was
    reads them."""
    if not plan.environment_touched:
        return set(loosened)
    answer = base_own.answer()
    return set(loosenings(plan.bundle.id, answer)) if answer is not None else set()


def _one_covered(tree: Path, bundle: bundles_mod.Bundle) -> list[str]:
    for path in sorted(p.relative_to(tree).as_posix() for p in tree.rglob("*") if p.is_file()):
        if patterns.matches_any(path, bundle.covers):
            return [path]
    return []


def _report_loosenings(
    report: rep.Report, loosened: Mapping[Key, list[str]], floors: Floors, before: set[Key]
) -> None:
    """Each loosening, with its reason; one with none fails unless the base had it with
    none (DEC-005 point 8)."""
    for key in sorted(loosened):
        bundle, tool, setting = key
        files = sorted(set(loosened[key]))
        more = f" and {len(files) - 1} more" if len(files) > 1 else ""
        where = f" (for {files[0]}{more})" if files else ""
        reason = _reason(floors.head, key)
        if reason is not None:
            report.findings.append(
                rep.Finding(
                    rep.REPORTED,
                    rep.LOOSENING,
                    f"{setting} loosened in the project's settings{where}: {reason}",
                    bundle=bundle,
                    tool=tool,
                )
            )
            continue
        if key in before and _reason(floors.base, key) is None:
            report.findings.append(
                rep.Finding(
                    rep.REPORTED,
                    rep.LOOSENING,
                    f"{setting} loosened in the project's settings{where}, with no reason, "
                    f"as at the base; give it one in {FLOOR_FILE}",
                    bundle=bundle,
                    tool=tool,
                )
            )
            continue
        report.findings.append(
            rep.Finding(
                rep.NEW,
                rep.NO_REASON,
                f"{setting} loosened in the project's settings{where} with no reason: give "
                f'it one in {FLOOR_FILE}, as {{"bundle": "{bundle}", "tool": "{tool}", '
                f'"setting": "{setting}", "reason": "..."}} under `loosenings`, or '
                f"set it back",
                bundle=bundle,
                tool=tool,
            )
        )
