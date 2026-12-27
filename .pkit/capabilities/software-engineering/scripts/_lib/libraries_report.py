"""What the check of libraries found: each package or file it fails, by the condition broken,
and what it read, as text for a person and as one JSON document
([software-engineering:DEC-016-technology-choices] point 3)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from _lib.libraries_bounds import Bounds

DOCUMENT_VERSION = 1

# What a run is asked: all of a change, what of it needs no environment installed from its
# lock, or the names a design proposes. Only a pass of the first is a pass of the change.
CHANGE = "change"
BEFORE_INSTALL = "before-install"
PROPOSAL = "proposal"

# The conditions, by the name a finding gives (COR-081 point 4; DEC-016 point 3).
UNREADABLE = "unreadable"
NO_READER = "no-reader"
NO_ANSWER = "no-answer"
UNREAD = "unread"
SOURCE = "source"
MISSING = "missing"
FILES = "files"
NEAR_SPELLING = "near-spelling"
UNCOUNTED = "uncounted"
AGE = "age"
VULNERABILITY = "vulnerability"
LICENCE = "licence"
KEPT = "kept"
CHECK_TOOL = "check-tool"
PLUGIN = "plugin"
PLUGIN_UNKNOWN = "plugin-unknown"
UNPINNED = "unpinned"
STALE_LOCK = "stale-lock"
NO_LINE = "no-line"
TABLE = "table"


def _printable(line: str) -> str:
    """The line with each character that would move a terminal, or start a line of its own,
    shown as a question mark: a registry's words are among the messages."""
    return "".join(c if c.isprintable() else "?" for c in line)


@dataclass(frozen=True)
class Finding:
    """One thing that fails the check."""

    condition: str
    message: str
    language: str | None = None
    package: str | None = None
    version: str | None = None
    file: str | None = None

    def document(self) -> dict[str, Any]:
        return {
            "condition": self.condition,
            "language": self.language,
            "package": self.package,
            "version": self.version,
            "file": self.file,
            "message": self.message,
        }

    def text(self) -> str:
        subject = " ".join(filter(None, (self.package, self.version))) or self.file
        named = f"{subject}: " if subject else ""
        return f"FAILED  {self.condition}: {named}{self.message}"


@dataclass(frozen=True)
class Read:
    """What the check read of one language: of the files the change touches, those that name or
    lock packages; the packages judged, each at its version; and each file of the project that
    names packages it could not read, whether or not the change touches it."""

    language: str
    registry: str
    files: tuple[str, ...] = ()
    packages: tuple[tuple[str, str | None], ...] = ()
    unread: tuple[tuple[str, str], ...] = ()

    def document(self) -> dict[str, Any]:
        return {
            "id": self.language,
            "registry": self.registry,
            "files": list(self.files),
            "packages": [{"package": p, "version": v} for p, v in self.packages],
            "unread": [{"file": file, "why": why} for file, why in self.unread],
        }

    def text(self) -> list[str]:
        named = ", ".join(" ".join(filter(None, p)) for p in self.packages) or "none"
        lines = [f"{self.language}: read against {self.registry}: {named}"]
        if self.files:
            lines.append(f"  the change's files it read: {', '.join(self.files)}")
        lines += [f"  not read: {file}: {why}" for file, why in self.unread]
        return lines


@dataclass
class Report:
    asked: str
    bounds: Bounds
    base: dict[str, Any] | None = None
    head: dict[str, Any] | None = None
    read: list[Read] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    def fail(self, condition: str, message: str, language: str | None = None) -> None:
        self.findings.append(Finding(condition, message, language))

    @property
    def passed(self) -> bool:
        return not self.findings

    def document(self) -> dict[str, Any]:
        return {
            "schema_version": DOCUMENT_VERSION,
            "asked": self.asked,
            "passed": self.passed,
            "base": self.base,
            "head": self.head,
            "bounds": self.bounds.document(),
            "languages": [read.document() for read in self.read],
            "findings": [finding.document() for finding in dict.fromkeys(self.findings)],
        }

    def text(self) -> str:
        bounds = self.bounds
        lines = [
            f"bounds: licences {', '.join(bounds.licences) or 'none, so every one fails'}; "
            f"a version at least {bounds.age_days:g} day(s) old; "
            f"kept for the person: {', '.join(bounds.kept) or 'none'}; table {bounds.table}",
        ]
        for read in self.read:
            lines += read.text()
        findings = list(dict.fromkeys(self.findings))
        lines += [finding.text() for finding in findings]
        lines.append(f"failed: {len(findings)} finding(s)" if findings else self._pass())
        return "".join(f"{_printable(line)}\n" for line in lines)

    def _pass(self) -> str:
        if self.asked == PROPOSAL:
            return "passed: each name proposed may be chosen"
        languages = ", ".join(read.language for read in self.read)
        if self.asked == BEFORE_INSTALL:
            return (
                "passed so far: install the environment from the lock, then run the check "
                "again without --before-install, which reads the plugins"
            )
        return (
            f"passed: every package the change moves in its files read above, for {languages}; "
            f"the check says nothing of any other file the change touches"
        )
