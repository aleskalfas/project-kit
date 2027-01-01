"""The words and shapes of the bundle's answer
([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 2 to 4).

Data alone: the tools' names, the rules the adapter names itself, the measures with the
Biome rule each is read from, a finding's form, and one part of the full answer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

#: The tools, as the bundle's entry and its findings name them. The adapter counts lines and
#: finds missing reasons; `tsc` is TypeScript's checker.
BIOME = "biome"
ADAPTER = "js-adapter"
TSC = "tsc"

#: The rule of a file Biome's formatter would change.
FORMAT = "format"

#: The measures.
FILE_LINES = "file-lines"
STATEMENTS = "function-statements"
COMPLEXITY = "complexity"
PARAMETERS = "parameters"
MEASURES = (FILE_LINES, STATEMENTS, COMPLEXITY, PARAMETERS)


@dataclass(frozen=True)
class SizeRule:
    """The rule of Biome's that measures a function, and the option that sets its limit."""

    measure: str
    option: str


#: Each rule of Biome's whose findings are measures, by its name.
SIZE_RULES = {
    "nursery/noExcessiveStatementsPerFunction": SizeRule(STATEMENTS, "max"),
    "complexity/noExcessiveCognitiveComplexity": SizeRule(COMPLEXITY, "maxAllowedComplexity"),
    "complexity/useMaxParams": SizeRule(PARAMETERS, "max"),
}

#: The rules of the bundle's own patterns.
PAGE_WRITES = "plugin/page-writes"
STYLE_COLOURS = "plugin/style-colours"
ELEMENT_COLOURS = "plugin/element-colours"
HEX_COLOURS = "style/noHexColors"

#: Biome's rule that refuses the calls that write markup.
MARKUP_CALLS = "nursery/noJsRestrictedProperties"

#: The rules that find a colour, which hold outside the files the project names for them.
COLOURS = (HEX_COLOURS, STYLE_COLOURS, ELEMENT_COLOURS)


def finding(tool: str, rule: str, file: str, line: int | None, message: str) -> dict[str, Any]:
    """A finding in the form of the floor's companion schema."""
    return {"tool": tool, "rule": rule, "file": file, "line": line, "message": message}


@dataclass
class Answer:
    """The full answer as it is gathered, one project of the tree after another."""

    findings: list[dict[str, Any]] = field(default_factory=list)
    missing: list[dict[str, str]] = field(default_factory=list)
    settings: list[dict[str, Any]] = field(default_factory=list)
    bundle_settings: list[dict[str, Any]] = field(default_factory=list)
    measures: list[dict[str, Any]] = field(default_factory=list)
    numbers: list[dict[str, Any]] = field(default_factory=list)
    exceptions: list[dict[str, Any]] = field(default_factory=list)

    def document(self) -> dict[str, Any]:
        """The answer as the companion schema gives it."""
        return {
            "findings": self.findings,
            "missing": self.missing,
            "settings": self.settings,
            "bundle_settings": self.bundle_settings,
            "environment": None,
            "measures": self.measures,
            "numbers": self.numbers,
            "exceptions": self.exceptions,
        }
