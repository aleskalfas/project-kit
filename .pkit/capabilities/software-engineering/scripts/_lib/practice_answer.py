"""The one answer every reader of the pages of good practice takes, as a document and as text
(ADR-116 point 6).

The document is `pkit software-engineering pages --json`'s, whose form the capability's README
states. The text is the same answer for an agent to read: the pages that bind on each path
asked about, then each page and each file of the conventions in full, in reading order.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib.commit_tree import Unresolved
from _lib.conventions import Conventions
from _lib.practice import Page, binding
from _lib.practice_source import Practice

#: The version of the document. It rises only on a change that breaks its readers (ADR-097).
SCHEMA_VERSION = 1

#: What sets each page's and each file's heading apart from its text.
_RULE = "=" * 78


@dataclass(frozen=True)
class Asked:
    """What the reader asked: the head and the base branch it gave, where it gave them, and
    the paths. `commit` is the one the answer is read at, None where it names none."""

    commit: str | None
    paths: tuple[str, ...] = ()
    head: str | None = None
    base: str | None = None


@dataclass(frozen=True)
class Answer:
    """The answer at one commit: `unresolved` says why there is none, and the fix."""

    asked: Asked
    practice: Practice = field(default_factory=Practice)
    conventions: Conventions = field(default_factory=Conventions)
    unresolved: Unresolved | None = None

    @property
    def pages(self) -> tuple[Page, ...]:
        return self.practice.selection.pages

    def document(self) -> dict[str, Any]:
        """The answer as one JSON document, whose keys the README states."""
        failed = self.unresolved
        return {
            "schema_version": SCHEMA_VERSION,
            "outcome": "resolved" if failed is None else "unresolved",
            "why": None if failed is None else failed.why,
            "fix": None if failed is None else failed.fix,
            "commit": self.asked.commit,
            "head": self.asked.head,
            "base": self.asked.base,
            "repaired": list(self.practice.repaired),
            "kinds": [
                {
                    "kind": kind.name,
                    "covers": list(kind.covers),
                    "excludes": [
                        {"pattern": left_out.pattern, "reason": left_out.reason}
                        for left_out in kind.exclusions
                    ],
                }
                for kind in self.practice.kinds
            ],
            "pages": [
                {
                    "id": page.id,
                    "page": page.path,
                    "kind": page.kind,
                    "covers": None if page.covers is None else list(page.covers),
                    "place": page.place,
                    "text": self.practice.texts[page.path],
                }
                for page in self.pages
            ],
            "paths": [
                {
                    "path": path,
                    "pages": [{"id": page.id, "place": page.place} for page in self._binding(path)],
                }
                for path in self.asked.paths
            ],
            "conventions": {
                "entries": list(self.conventions.entries),
                "files": [{"path": path, "text": text} for path, text in self.conventions.files],
                "unread": [
                    {"entry": entry, "reason": reason} for entry, reason in self.conventions.unread
                ],
            },
            "set_aside": [
                {"id": page.id, "page": page.path, "kind": page.kind, "reason": _unnamed(page)}
                for page in self.practice.selection.set_aside
            ],
            "information": [
                {"id": page.id, "message": _ahead(page)}
                for page in self.pages
                if page.written_ahead
            ],
        }

    def text(self) -> str:
        """The answer as text, each page and each file of the conventions in full."""
        at = f"at commit {self.asked.commit}" if self.asked.commit else "at no commit"
        if self.unresolved is not None:
            return f"unresolved {at}\nwhy: {self.unresolved.why}\nfix: {self.unresolved.fix}"
        lines = [f"resolved {at}"]
        lines += [
            f"{point} is answered as though the project's file were empty: this change repairs it"
            for point in self.practice.repaired
        ]
        lines += self._listing()
        for page in self.pages:
            lines += _whole(
                f"page {page.id}, place {page.place}: {page.path}", self.practice.texts[page.path]
            )
        for path, text in self.conventions.files:
            lines += _whole(f"the project's conventions, over every page: {path}", text)
        return "\n".join(lines)

    def _listing(self) -> list[str]:
        """What the answer gives, before the texts."""
        lines = ["", "The pages, in the order to read them. Place 1 holds over 2, and 2 over 3:"]
        lines += [
            f"  - {page.id}, place {page.place}, binds on {self._reach(page)}"
            for page in self.pages
        ] or ["  - none"]
        lines += ["", "The project's conventions, which hold over every page, read last:"]
        lines += [f"  - {path}" for path, _ in self.conventions.files] or ["  - none"]
        lines += [f"  - not read: {entry}, as {why}" for entry, why in self.conventions.unread]
        if self.asked.paths:
            lines += ["", "The pages that bind on each path, the place that holds first:"]
            for path in self.asked.paths:
                bound = ", ".join(f"{page.id} (place {page.place})" for page in self._binding(path))
                lines.append(f"  - {path}: {bound or 'none'}")
        told = [_unnamed(page) for page in self.practice.selection.set_aside]
        told += [_ahead(page) for page in self.pages if page.written_ahead]
        if told:
            lines += ["", "For information:", *(f"  - {line}" for line in told)]
        return lines

    def _binding(self, path: str) -> list[Page]:
        return binding(path, self.pages, self.practice.kinds)

    def _reach(self, page: Page) -> str:
        """The files `page` binds on, in words."""
        parts: list[str] = []
        for kind in self.practice.kinds:
            if kind.name == page.kind:
                left_out = [exclusion.pattern for exclusion in kind.exclusions]
                parts.append(
                    f"the files of the kind {kind.name} ({_patterns(kind.covers)}"
                    + (f"; not {_patterns(left_out)}" if left_out else "")
                    + ")"
                )
        if page.covers is not None:
            parts.append(_patterns(page.covers))
        return " that match ".join(parts) or "every file"


def _patterns(patterns: Sequence[str]) -> str:
    return ", ".join(f"`{pattern}`" for pattern in patterns)


def _unnamed(page: Page) -> str:
    return (
        f"the page {page.id!r} reaches no agent: software-engineering names no kind {page.kind!r}"
    )


def _ahead(page: Page) -> str:
    return (
        f"the page {page.id!r} names no files, so it binds on every file, beside the general "
        f"page: upgrade the capability {page.origin!r} to a version whose page names its files"
    )


def _whole(heading: str, text: str) -> list[str]:
    return ["", _RULE, heading, _RULE, text.rstrip("\n")]
