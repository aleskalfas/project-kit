"""The project's interpreter: the forms of suppression one file holds, and where an exception
for a copy holds ([software-engineering-python:DEC-001-python-floor] point 7;
[software-engineering-python:DEC-002-duplicate-code-check] point 5).

Each form is read from the file's comments, with the reason after it on its line, or for a
form read only alone on its line, the comment on the line directly above:

- exceptions: ruff's `# noqa: <rules>`, pyright's `# pyright: ignore[<rules>]`, and
  `# floor: allow[<names>]`, which takes the counter's measures and the finder's rule;
- loosenings: ruff's `# ruff: noqa: <rules>`, and `# flake8: noqa: <rules>`, which ruff
  reads as it, the formatter's `# fmt: skip`, and its `# fmt: off` and `# yapf: disable`,
  read alone on their line; and a `# pyright:` comment alone on its line that lowers the
  file's mode, `basic`, or lowers a rule the bundle's settings turn on, to a lower severity,
  as `reportOptionalMemberAccess=warning`, or, for a rule set on or off, to `false`, as
  `analyzeUnannotatedFunctions=false`. A comment that sets a rule they leave off lowers
  nothing, so `reportUnusedCallResult=warning` is a tightening, and is not reported; nor
  does one that sets a rule pyright reads in no comment, which pyright reports itself.

A `noqa` is read as ruff reads it: in any case, and with any text after its rules, of which
only the text after a second `#` is its reason. Each form is reported, a `floor: allow` once
for each tool whose names it takes: the finder for `duplicate-code`, and the counter for the
rest. One with no reason is one finding of the rule `reason-missing`, under the tool of its
first name a tool takes, and a `# floor: allow[...]` that names nothing a tool takes one of
`exception-names-nothing`, under the counter. A `noqa` that names no rule is ruff's own
finding, PGH004, so it is reported with no finding here. A `# pyright: ignore` that names no
rule is a finding of the rule `ignore-names-no-rule`, under pyright, and no other.

It reads no file and runs nothing: it is given the file's text.
"""

from __future__ import annotations

import io
import re
import tokenize
from dataclasses import dataclass, field
from typing import Any

from _lib import answer, pyright_rules

REASON_MISSING = "reason-missing"
NAMES_NOTHING = "exception-names-nothing"
IGNORE_NAMES_NO_RULE = "ignore-names-no-rule"

EXCEPTION = "exception"
LOOSENING = "loosening"

#: The form of an exception the counter and the finder read.
FLOOR_ALLOW = "floor: allow"

_REASON = r"(?:\s*#\s*(?P<reason>\S.*?))?\s*$"
_FLOOR_ALLOW = re.compile(r"#\s*floor:\s*allow\[(?P<names>[^\]]*)\]" + _REASON)
# ruff obeys a `noqa` in any case, with any text after its rules; only text after a second
# `#` is its reason. The rules' codes stay upper case, as ruff reads none other.
_NOQA_RULES = r"(?i:noqa)\b(?:\s*:\s*(?P<names>[A-Z]+[0-9]+(?:[\s,]+[A-Z]+[0-9]+)*))?(?P<rest>.*)$"
_RUFF_NOQA = re.compile(r"#\s*(?P<tool>ruff|flake8)\s*:\s*" + _NOQA_RULES)
_NOQA = re.compile(r"#\s*" + _NOQA_RULES)
#: The forms whose blanket use, naming no rule, is ruff's own finding, PGH004.
_BLANKET = ("noqa", "ruff: noqa", "flake8: noqa")
_FMT_SKIP = re.compile(r"#\s*fmt:\s*skip\b" + _REASON)
_ALONE = re.compile(r"#\s*(?:fmt:\s*off|yapf:\s*disable)\s*$")
# pyright reads `ignore` after any `#` of a comment, and its rules in brackets; only text
# after a further `#` is a reason. Its other directives it reads only alone on their line.
_PYRIGHT_IGNORE = re.compile(r"#\s*pyright:\s*ignore(?:\s*\[(?P<names>[^\]]*)\])?(?P<rest>.*)$")
_PYRIGHT_DIRECTIVES = re.compile(r"^#\s*pyright:(?P<directives>.*)$")
#: The severities that lower a rule pyright's settings set.
_LOWERED = ("false", "none", "information", "warning")

#: The rules the bundle's settings turn on: those of their mode, the `typeCheckingMode` of
#: `settings/pyright.json`. Only a comment that lowers one of these loosens pyright.
BUNDLE_RULES = pyright_rules.in_force("standard")

#: Every name a `floor: allow` takes, in the order the tools come.
_TAKEN = tuple(name for names in answer.ALLOW_NAMES.values() for name in names)


@dataclass(frozen=True)
class Allow:
    """One `# floor: allow[...]`: its line, the names it takes, its reason, and whether it
    stands alone on its line."""

    line: int
    names: tuple[str, ...]
    reason: str | None
    alone: bool


@dataclass
class Forms:
    """The forms of suppression one file holds: each entry reported, the findings on them,
    and each `# floor: allow[...]`."""

    path: str
    reported: list[dict[str, Any]] = field(default_factory=list)
    findings: list[dict[str, Any]] = field(default_factory=list)
    allows: list[Allow] = field(default_factory=list)

    def add(
        self, tool: str, kind: str, form: str, line: int, names: list[str], reason: str | None
    ) -> None:
        self.reported.append(
            {
                "tool": tool,
                "file": self.path,
                "line": line,
                "kind": kind,
                "form": form,
                "names": names,
                "reason": reason,
            }
        )

    def unreasoned(
        self, tool: str, kind: str, form: str, line: int, names: list[str], reason: str | None
    ) -> None:
        """A finding where the form gives no reason, but for a blanket `noqa`."""
        if reason is None and (names or form not in _BLANKET):
            self.findings.append(
                answer.finding(
                    tool,
                    REASON_MISSING,
                    self.path,
                    line,
                    f"the {kind} `# {form}` gives no reason: write it after the form, "
                    f"as `# {form}{_listed(names)}  # <reason>`",
                )
            )


def read(path: str, source: str, first_statement: int | None) -> Forms:
    """The forms of suppression in one file, `first_statement` the line of its first
    statement (module docstring)."""
    forms = Forms(path)
    comments = _comments(source)
    previous: dict[int, tuple[str, bool]] = {row: (text, alone) for row, text, alone in comments}
    for row, text, alone in comments:
        allow = _FLOOR_ALLOW.search(text)
        if allow:
            _floor_allow(forms, row, _names(allow.group("names")), allow.group("reason"), alone)
            continue
        file_wide = _RUFF_NOQA.search(text)
        if file_wide:
            names = _names(file_wide.group("names"))
            form = f"{file_wide.group('tool')}: noqa"
            _ruff(forms, LOOSENING, form, row, names, _after_hash(file_wide.group("rest")))
        else:
            noqa = _NOQA.search(text)
            if noqa:
                names = _names(noqa.group("names"))
                _ruff(forms, EXCEPTION, "noqa", row, names, _after_hash(noqa.group("rest")))
        skip = _FMT_SKIP.search(text)
        if skip:
            _ruff(forms, LOOSENING, "fmt: skip", row, [], skip.group("reason"))
        if alone and _ALONE.match(text.strip()):
            _ruff(forms, LOOSENING, text.lstrip("#").strip(), row, [], _above(previous, row))
        _pyright(forms, row, text, alone, previous)
    return forms


def _above(previous: dict[int, tuple[str, bool]], row: int) -> str | None:
    """The reason of a form read only alone on its line: the comment alone on the line
    directly above it, unless that comment is itself such a form."""
    above = previous.get(row - 1)
    if above is None or not above[1]:
        return None
    text = above[0].strip()
    if _ALONE.match(text) or _PYRIGHT_DIRECTIVES.match(text):
        return None
    return text.lstrip("#").strip() or None


def _pyright(
    forms: Forms, row: int, text: str, alone: bool, previous: dict[int, tuple[str, bool]]
) -> None:
    """pyright's forms in one comment: an exception for its line, or, alone on its line, a
    comment that lowers the file's mode or a rule's severity."""
    ignore = _PYRIGHT_IGNORE.search(text)
    if ignore:
        names = _names(ignore.group("names"))
        reason = _after_hash(ignore.group("rest"))
        forms.add(answer.PYRIGHT, EXCEPTION, "pyright: ignore", row, names, reason)
        if names:
            forms.unreasoned(answer.PYRIGHT, EXCEPTION, "pyright: ignore", row, names, reason)
        else:
            forms.findings.append(
                answer.finding(
                    answer.PYRIGHT,
                    IGNORE_NAMES_NO_RULE,
                    forms.path,
                    row,
                    "`# pyright: ignore` names no rule: name the rules it excepts, as "
                    "`# pyright: ignore[<rule>]  # <reason>`",
                )
            )
        return
    directives = _PYRIGHT_DIRECTIVES.match(text.strip()) if alone else None
    if directives is None:
        return
    lowered = [d for d in _split(directives.group("directives")) if _lowers(d)]
    if lowered:
        reason = _above(previous, row)
        forms.add(answer.PYRIGHT, LOOSENING, "pyright", row, lowered, reason)
        if reason is None:
            forms.findings.append(
                answer.finding(
                    answer.PYRIGHT,
                    REASON_MISSING,
                    forms.path,
                    row,
                    f"the loosening `# pyright: {', '.join(lowered)}` gives no reason: write "
                    f"it as a comment on the line directly above it",
                )
            )


def _split(directives: str) -> list[str]:
    return [d.strip() for d in directives.split(",") if d.strip()]


def _lowers(directive: str) -> bool:
    """Whether a directive of a `# pyright:` comment lowers what the bundle's settings set:
    basic mode, a rule they turn on set to a lower severity, or one set on or off turned
    off."""
    name, equals, value = (part.strip() for part in directive.partition("="))
    if not equals:
        return name == "basic"
    if name not in BUNDLE_RULES or name in pyright_rules.CONFIGURATION_ONLY:
        return False
    lowered = ("false",) if name in pyright_rules.SWITCHES else _LOWERED
    return value.lower() in lowered


def excepts(allow: Allow, first: int, last: int, first_statement: int | None) -> bool:
    """Whether `allow` excepts the copy whose block runs from line `first` to `last`: it
    names `duplicate-code`, and lies on a line of the block, or alone on a line before the
    file's first statement, for the whole file (DEC-002 point 5)."""
    if answer.DUPLICATE_CODE not in allow.names:
        return False
    whole_file = allow.alone and (first_statement is None or allow.line < first_statement)
    return first <= allow.line <= last or whole_file


def _ruff(
    forms: Forms, kind: str, form: str, line: int, names: list[str], reason: str | None
) -> None:
    forms.add(answer.RUFF, kind, form, line, names, reason)
    forms.unreasoned(answer.RUFF, kind, form, line, names, reason)


def _floor_allow(forms: Forms, row: int, names: list[str], reason: str | None, alone: bool) -> None:
    """One `# floor: allow[...]`: an entry for each tool whose names it takes, the counter's
    with every name no other tool takes, and one finding where it gives no reason."""
    forms.allows.append(Allow(row, tuple(names), reason, alone))
    finder = [n for n in names if n in answer.ALLOW_NAMES[answer.FINDER]]
    counter = [n for n in names if n not in finder]
    if counter or not finder:
        forms.add(answer.COUNTER, EXCEPTION, FLOOR_ALLOW, row, counter, reason)
    if finder:
        forms.add(answer.FINDER, EXCEPTION, FLOOR_ALLOW, row, finder, reason)
    known = [n for n in names if n in _TAKEN]
    owner = answer.FINDER if known and known[0] in finder else answer.COUNTER
    forms.unreasoned(owner, EXCEPTION, FLOOR_ALLOW, row, names, reason)
    if not known:
        forms.findings.append(
            answer.finding(
                answer.COUNTER,
                NAMES_NOTHING,
                forms.path,
                row,
                f"`# floor: allow[...]` names nothing it takes; name one or more of "
                f"{', '.join(_TAKEN)}",
            )
        )


def _comments(source: str) -> list[tuple[int, str, bool]]:
    """Each comment: its line, its text, and whether it stands alone on its line."""
    found: list[tuple[int, str, bool]] = []
    lines = source.splitlines()
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT:
                row, col = token.start
                alone = not lines[row - 1][:col].strip()
                found.append((row, token.string, alone))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return found


def _names(text: str | None) -> list[str]:
    return [n for n in re.split(r"[\s,]+", text or "") if n]


def _after_hash(rest: str) -> str | None:
    """The reason in what follows a `noqa`'s rules: the text after a second `#`, or none."""
    _, hashed, reason = rest.partition("#")
    return (reason.strip() or None) if hashed else None


def _listed(names: list[str]) -> str:
    return f": {', '.join(names)}" if names else ""
