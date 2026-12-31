"""The floor's check's findings and its report ([software-engineering:DEC-005-floor-of-checks]
points 3 and 6).

Every finding takes one form: its bundle, its tool, its rule, its file, its line where it
has one, and its message, and a finding on a limit its measure, the limit, the value and
the item. Each has a *standing*: `new`, which fails the check, `held`, which the base
already had, or `reported`, a fact the check states and never fails on. The check prints
them for people, and as one document for programs (`document`).

The check's own findings name no tool, and take these rules:

- `uncovered`: a touched file no installed bundle covers, reported.
- `undeclared-kind`: a page, a style or a browser script the change adds that no kind of
  software the project declares covers, reported; and `kinds-unread`, that the declared
  kinds could not be read to tell, reported.
- `out-of-reach`: how many touched files the core or an installed capability owns, left
  out, reported.
- `removed`: a bundle the project removed with its reason, reported.
- `shared-tool`: two bundles naming one tool, reported.
- `missing-tool`: a tool a bundle could not run, which fails.
- `settings`: a file whose settings in force fall short of the bundle's, which fails and
  names the line that extends them.
- `unlinked`: an installed folder that is itself a link, or a package that leads out of the
  tree, which no copy links to, which fails.
- `no-answer`: a bundle whose command gave no answer, which fails.
- `refused`: a project's bundle the backbone's means would refuse, which fails.
- `unreadable`: the base, the head, the point or the floor's project file that could not be
  read, which fails.
- `exclusion`: an exclusion of the floor's project file, with its reason, reported; and
  `excluded`, a touched file it leaves out, reported, never as checked.
- `exception` and `loosening`: a form of suppression a checked file holds, or a setting of a
  tool's configuration looser than the bundle's, with its reason, reported.
- `no-reason`: an exclusion or a loosening of the tools' configuration with no reason, where
  the base gave it one or did not have it, which fails (DEC-005 point 8).
- `bound`: a longer time bound the project set for a bundle, reported.

A bundle's own findings are `new` or `held`, as the comparison with the base judges them
(`_lib.compare`), and so are its items over their limits, whose rule is their measure. Its
copy findings take `new` or `held` block by block, or are set aside and not reported
(`_lib.copy_step`; [software-engineering:DEC-012-copy-findings-by-origin] point 2).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

#: The version of the check's document (the CLI reference, `software-engineering check`).
DOCUMENT_VERSION = 1

NEW = "new"
HELD = "held"
REPORTED = "reported"

#: The rules of the check's own findings (module docstring).
UNCOVERED = "uncovered"
UNDECLARED_KIND = "undeclared-kind"
KINDS_UNREAD = "kinds-unread"
OUT_OF_REACH = "out-of-reach"
REMOVED = "removed"
SHARED_TOOL = "shared-tool"
MISSING_TOOL = "missing-tool"
SETTINGS = "settings"
UNLINKED = "unlinked"
NO_ANSWER = "no-answer"
REFUSED = "refused"
UNREADABLE = "unreadable"
EXCLUSION = "exclusion"
EXCLUDED = "excluded"
EXCEPTION = "exception"
LOOSENING = "loosening"
NO_REASON = "no-reason"
BOUND = "bound"

_LIMIT_KEYS = ("measure", "limit", "value", "item")


@dataclass(frozen=True)
class Finding:
    """One finding in the one form (module docstring)."""

    standing: str
    rule: str
    message: str
    bundle: str | None = None
    tool: str | None = None
    file: str | None = None
    line: int | None = None
    limit: Mapping[str, Any] = field(default_factory=dict)

    @property
    def fails(self) -> bool:
        return self.standing == NEW

    def as_document(self) -> dict[str, Any]:
        document: dict[str, Any] = {
            "bundle": self.bundle,
            "tool": self.tool,
            "rule": self.rule,
            "file": self.file,
            "line": self.line,
            "message": self.message,
            "standing": self.standing,
        }
        document.update({key: self.limit[key] for key in _LIMIT_KEYS if key in self.limit})
        return document


def from_bundle(bundle: str, finding: Mapping[str, Any], standing: str = NEW) -> Finding:
    """A finding a bundle's command printed, as the check states it."""
    return Finding(
        standing=standing,
        rule=str(finding["rule"]),
        message=str(finding["message"]),
        bundle=bundle,
        tool=str(finding["tool"]),
        file=str(finding["file"]),
        line=finding.get("line"),
        limit={key: finding[key] for key in _LIMIT_KEYS if key in finding},
    )


def restand(finding: Finding, standing: str) -> Finding:
    """The finding with another standing."""
    return dataclasses.replace(finding, standing=standing)


def no_answer(bundle: str, why: str, side: str) -> Finding:
    """The failing finding of a call of the bundle's command that gave no answer, `side`
    saying in words which call it was (DEC-005 point 6)."""
    return Finding(NEW, NO_ANSWER, f"its command gave no answer {side}: {why}", bundle=bundle)


@dataclass(frozen=True)
class Line:
    """The line a tool's configuration takes to extend a bundle's settings (DEC-005
    point 9), printed where the settings in force fall short."""

    bundle: str
    tool: str
    text: str
    place: str

    def as_document(self) -> dict[str, Any]:
        return {"bundle": self.bundle, "tool": self.tool, "text": self.text, "place": self.place}


@dataclass
class BundleRun:
    """What the check did with one bundle."""

    id: str
    origin: str
    files: list[str]
    ran: bool = False
    environment: str | None = None
    base_files: list[str] = field(default_factory=list)

    def as_document(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "origin": self.origin,
            "files": list(self.files),
            "base_files": list(self.base_files),
            "ran": self.ran,
            "environment": self.environment,
        }


@dataclass
class Report:
    """The check's whole answer."""

    base: Mapping[str, Any] | None = None
    head: Mapping[str, Any] | None = None
    bundles: list[BundleRun] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(f.fails for f in self.findings)

    def add_line(self, line: Line) -> None:
        if line not in self.lines:
            self.lines.append(line)

    def document(self) -> dict[str, Any]:
        return {
            "schema_version": DOCUMENT_VERSION,
            "passed": self.passed,
            "base": dict(self.base) if self.base is not None else None,
            "head": dict(self.head) if self.head is not None else None,
            "bundles": [b.as_document() for b in self.bundles],
            "findings": [f.as_document() for f in self.findings],
            "lines": [line.as_document() for line in self.lines],
        }

    def text(self) -> str:
        """The report for people: where it compared, each bundle and its findings, the
        facts it reports, the lines to add, and the verdict."""
        out: list[str] = []
        if self.base is not None and self.head is not None:
            out.append(
                f"The floor's check: {_head_words(self.head)}, against {_base_words(self.base)}"
            )
        for run in self.bundles:
            where = f", from {run.environment}" if run.environment else ""
            state = (
                f"{len(run.files)} file(s), against {len(run.base_files)} at the base{where}"
                if run.ran
                else "no touched file it covers"
            )
            out.append(f"  {run.id} ({run.origin}): {state}")
            mine = [f for f in self.findings if f.bundle == run.id]
            out.extend(_finding_line(f) for f in mine if f.standing != HELD)
            held = sum(1 for f in mine if f.standing == HELD)
            if held:
                out.append(
                    f"    held     {held} finding(s) the base already had (--json lists them)"
                )
        ran = {b.id for b in self.bundles}
        listed = (UNCOVERED, UNDECLARED_KIND)
        other = [f for f in self.findings if f.bundle not in ran and f.rule not in listed]
        if other:
            out.append("  The check itself:")
            out.extend(_finding_line(f) for f in other)
        uncovered = [f.file for f in self.findings if f.rule == UNCOVERED]
        if uncovered:
            out.append(
                f"  Covered by no installed bundle, so not checked: {len(uncovered)} file(s)"
            )
            out.extend(f"    {path}" for path in uncovered)
        undeclared = [f.file for f in self.findings if f.rule == UNDECLARED_KIND]
        if undeclared:
            out.append(
                f"  Warning: a web page's files that no kind of software the project declares "
                f"covers: {len(undeclared)} file(s)"
            )
            out.extend(f"    {path}" for path in undeclared)
            out.append(
                "    The web frontend's page of good practice does not bind on them. This change "
                "goes on. Name a follow-up that declares the kind `web-frontend` for them in a "
                "change of its own, unless the person said no to it or an open issue proposes it."
            )
        if self.lines:
            out.append("  Add to each tool's configuration, in a change the project reviews:")
            for line in self.lines:
                out.append(f"    {line.tool} ({line.bundle}), {line.place}:")
                out.append(f"      {line.text}")
        failing = sum(1 for f in self.findings if f.fails)
        if failing:
            out.append(f"Failed: {failing} finding(s) fail the check.")
        else:
            out.append("Passed: no finding fails the check.")
        return "\n".join(out) + "\n"


def _finding_line(finding: Finding) -> str:
    where = finding.file or ""
    if finding.file and finding.line:
        where += f":{finding.line}"
    rule = f"{finding.tool} {finding.rule}" if finding.tool else finding.rule
    parts = [f"    {finding.standing:<8}", where, rule, finding.message]
    return "  ".join(part for part in parts if part)


def _base_words(base: Mapping[str, Any]) -> str:
    fork = base.get("fork")
    tip = str(base.get("tip", ""))[:12]
    if fork:
        return f"the base {base.get('ref')} where the head left it, {str(fork)[:12]}"
    return f"the base {base.get('ref')} at {tip}, where the head left it"


def _head_words(head: Mapping[str, Any]) -> str:
    commit = head.get("commit")
    return f"the commit {str(commit)[:12]}" if commit else "the working tree"
