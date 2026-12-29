"""The check's findings, each with a severity from validation's shared set (COR-055 point 4), where
it lies, what was found in plain words, and its label, a short stable name of its kind that the
capability's README lists."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

ERROR = "error"
WARNING = "warning"
INFO = "info"

#: The order findings print in, the failing first.
ORDER = {ERROR: 0, WARNING: 1, INFO: 2}


@dataclass(frozen=True)
class Finding:
    """One thing the check found: `location` is a file relative to the project root, with `#` and a
    JSON Pointer where it lies within the file, or, in a sketch's page, `:` and its line."""

    severity: str
    location: str
    message: str
    label: str

    def __post_init__(self) -> None:
        if self.severity not in ORDER:
            raise ValueError(f"unknown severity {self.severity!r}")

    def as_data(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "location": self.location,
            "message": self.message,
            "label": self.label,
        }

    def text(self) -> str:
        """The finding as the check prints it, on two lines."""
        return f"  {self.severity:<8}{self.location}  [{self.label}]\n    {self.message}"


def ordered(found: Iterable[Finding]) -> list[Finding]:
    """`found`, the failing first, then by where each lies, each kept once."""
    unique = list(dict.fromkeys(found))
    return sorted(unique, key=lambda f: (ORDER[f.severity], f.location, f.label, f.message))


def document(summary: list[str], found: Iterable[Finding]) -> dict[str, Any]:
    """The findings document validation reads: `{"summary": [...], "findings": [...]}`."""
    return {"summary": summary, "findings": [f.as_data() for f in ordered(found)]}
