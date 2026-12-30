"""The forms of suppression a file holds
([software-engineering-javascript:DEC-001-javascript-typescript-floor] point 4).

- **Exceptions:** `biome-ignore lint/<group>/<rule>: <reason>`,
  `floor: allow[<measure>]: <reason>` and `@ts-expect-error: <reason>`.
- **Loosenings,** wider than a line: Biome's `biome-ignore-all` and `biome-ignore-start`, its
  `biome-ignore format`, and `@ts-nocheck`, whose reason is the comment alone on the line
  above, since TypeScript reads nothing after the word.
- **Refused:** `jscpd`'s marks. `@ts-ignore` is Biome's own finding, `suspicious/noTsIgnore`.

Each form but a refused one is reported. One with no reason is a finding, `reason-missing`,
and one that names no rule or no measure is `exception-names-nothing`. A form is read where a
comment, or a line of a longer one, starts with it.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from _lib import answer
from _lib.source import Source

REASON_MISSING = "reason-missing"
NAMES_NOTHING = "exception-names-nothing"
REFUSED = "form-refused"

EXCEPTION = "exception"
LOOSENING = "loosening"

#: The text a file holds where it may hold a form: only then is its syntax tree read.
_MAY_HOLD = re.compile(r"biome-ignore|floor:|@ts-(?:expect-error|nocheck)|jscpd:ignore")

_REASON = r"(?:\s*:\s*(?P<reason>.*))?$"
_BIOME = re.compile(r"biome-ignore(?P<wide>-all|-start|-end)?\s+(?P<names>[^:]*)" + _REASON)
_ALLOW = re.compile(r"floor:\s*allow\[(?P<names>[^\]]*)\]" + _REASON)
_EXPECT_ERROR = re.compile(r"@ts-expect-error\b\s*:?\s*(?P<reason>.*)$")
_NO_CHECK = re.compile(r"@ts-nocheck\b")
_JSCPD = re.compile(r"jscpd:ignore-(?:start|end)")
_ANY = (_BIOME, _ALLOW, _EXPECT_ERROR, _NO_CHECK, _JSCPD)

#: A rule of Biome's or a pattern of the bundle's, named whole, or the formatter.
_NAMED = re.compile(r"lint/[A-Za-z0-9]+/[A-Za-z0-9-]+(?:\([^)]*\))?|format")
_PLACEHOLDER = "<explanation>"
_MARKS = re.compile(r"^(?://+|/\*+|\*(?!/))?\s*|\s*\*+/$")


@dataclass(frozen=True)
class Allow:
    """One `floor: allow[...]`: its line, the byte its comment starts at, and the measures it
    names."""

    line: int
    start: int
    names: tuple[str, ...]


@dataclass
class Forms:
    """What one file holds: each form reported, the findings on them, each `floor: allow`,
    and the lines of Biome's forms this module's own findings answer for."""

    file: str
    reported: list[dict[str, Any]] = field(default_factory=list)
    findings: list[dict[str, Any]] = field(default_factory=list)
    allows: list[Allow] = field(default_factory=list)
    answered: set[int] = field(default_factory=set)

    def _add(
        self, tool: str, kind: str, form: str, line: int, names: list[str], reason: str | None
    ) -> None:
        self.reported.append(
            {
                "tool": tool,
                "file": self.file,
                "line": line,
                "kind": kind,
                "form": form,
                "names": names,
                "reason": reason,
            }
        )

    def _find(self, tool: str, rule: str, line: int, message: str) -> None:
        self.findings.append(answer.finding(tool, rule, self.file, line, message))

    def biome(self, line: int, wide: str | None, names: list[str], reason: str | None) -> None:
        """One of Biome's forms, but the end of a range, which its start answers for."""
        form = f"biome-ignore{wide or ''}"
        kind = LOOSENING if wide or names == ["format"] else EXCEPTION
        self._add(answer.BIOME, kind, form, line, [n.removeprefix("lint/") for n in names], reason)
        if not names or not all(_NAMED.fullmatch(n) for n in names):
            whole = f"{form} lint/<group>/<rule>: <reason>"
            message = f"`{form}` names no one rule: name it whole, as `{whole}`"
            self._find(answer.BIOME, NAMES_NOTHING, line, message)
        elif reason is None:
            self._find(answer.BIOME, REASON_MISSING, line, _unreasoned(f"{form} {' '.join(names)}"))
        else:
            return
        self.answered.add(line)

    def allow(self, allow: Allow, reason: str | None) -> None:
        """One `floor: allow[...]`."""
        self.allows.append(allow)
        self._add(answer.ADAPTER, EXCEPTION, "floor: allow", allow.line, list(allow.names), reason)
        written = f"floor: allow[{', '.join(allow.names)}]"
        if not allow.names or not all(n in answer.MEASURES for n in allow.names):
            taken = ", ".join(answer.MEASURES)
            message = f"`{written}` names no measure of the floor's: name one or more of {taken}"
            self._find(answer.ADAPTER, NAMES_NOTHING, allow.line, message)
        elif reason is None:
            self._find(answer.ADAPTER, REASON_MISSING, allow.line, _unreasoned(written))

    def typescript(self, kind: str, form: str, line: int, reason: str | None) -> None:
        """One of TypeScript's forms."""
        self._add(answer.ADAPTER, kind, form, line, [], reason)
        if reason is None:
            above = f"`{form}` gives no reason: write it in a comment of its own on the line above"
            message = above if kind == LOOSENING else _unreasoned(form)
            self._find(answer.ADAPTER, REASON_MISSING, line, message)

    def refused(self, line: int, form: str) -> None:
        """A form the floor refuses, whatever its reason."""
        message = f"`{form}` is a mark the floor refuses, whatever its reason: take it out"
        self._find(answer.ADAPTER, REFUSED, line, message)


def read(source: Source) -> Forms:
    """The forms of suppression in one file (module docstring)."""
    forms = Forms(source.file)
    if not _MAY_HOLD.search(source.text):
        return forms
    for comment in source.tree.comments:
        for line, text in _lines(comment.line, comment.text):
            if found := _BIOME.match(text):
                names = found["names"].split()
                if found["wide"] != "-end" and not text.startswith("biome-ignore assist"):
                    forms.biome(line, found["wide"], names, _given(found["reason"]))
            elif found := _ALLOW.match(text):
                names = [n.strip() for n in found["names"].split(",") if n.strip()]
                allow = Allow(line, comment.start, tuple(names))
                forms.allow(allow, _given(found["reason"]))
            elif found := _EXPECT_ERROR.match(text):
                forms.typescript(EXCEPTION, "@ts-expect-error", line, _given(found["reason"]))
            elif _NO_CHECK.match(text):
                forms.typescript(LOOSENING, "@ts-nocheck", line, _above(source, line))
            elif found := _JSCPD.match(text):
                forms.refused(line, found.group())
    return forms


def _lines(first: int, comment: str) -> Iterator[tuple[int, str]]:
    """Each line of a comment without its marks, with its number."""
    for offset, line in enumerate(comment.split("\n")):
        yield first + offset, _MARKS.sub("", line.strip())


def _unreasoned(written: str) -> str:
    return f"`{written}` gives no reason: write it after a colon, as `{written}: <reason>`"


def _given(reason: str | None) -> str | None:
    text = (reason or "").strip()
    return None if text in ("", _PLACEHOLDER) else text


def _above(source: Source, line: int) -> str | None:
    """The text of the comment that ends alone on the line above `line`, unless it is a form."""
    for comment in source.tree.comments:
        if comment.last == line - 1:
            _, text = list(_lines(comment.line, comment.text))[-1]
            alone = source.lines[comment.line - 1].lstrip().startswith(("//", "/*"))
            return text if alone and text and not any(f.match(text) for f in _ANY) else None
    return None
