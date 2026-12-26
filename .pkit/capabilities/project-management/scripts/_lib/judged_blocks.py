"""Judged blocks, their contests and the person's rulings, as a pull request keeps
them ([project-management:DEC-091-judged-blocks] point 4).

A judged block is a `[block]` finding written `[block] (judged: <the line>)`
(`agent_verdicts.Finding.judged`). A builder that holds the change does not break
the line contests it, and the person who authorises the merge rules on the
contest: upheld, or for the builder. Each is a comment on the pull request in one
fixed form, so every later step can read it back — a fix round, a review of a
later head, the landing command:

    <!-- pkit-audit -->
    Contest of a judged block (project-management DEC-091).

    Reviewer: `code-reviewer`, verdict at 1a2b3c4
    Line judged: a function does one job
    Finding: [block] (judged: a function does one job) `orders.py` …
    The builder's reason: the export is part of printing reports.

    <!-- pkit-judged-block v=1 kind=contest reviewer=… head=… line=… finding=… reason=… -->
    <!-- pkit-audit-key: judged-block-contest:… -->

The lines above the marker are for a person; the marker line is what a command
reads, each value encoded as the audit log encodes one (`audit_log.encode`). A
ruling says `Ruling on a contest of a judged block: for the builder` (or
`upheld`), gives the person's reason, and carries `kind=ruling` and
`ruling=builder` (or `upheld`) in its marker.

A comment counts only where its first line is the audit marker, its marker line
stands outside any fenced block, and it was posted by an account the repository
grants or by the account this clone posts as, as the line of changes reads a
person's bypass of a clash (`_lib.clashes`). Like the guard of DEC-035, this
catches mistakes and is no security boundary (DEC-091 point 4).

Pure: no `gh` call. The commands that post the two comments are
`_lib.judged_block_verbs`'; `land-work` reads them through `standing`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import unquote

try:
    from agent_verdicts import TAG_BLOCK, Finding, findings  # type: ignore[import-not-found]
    from audit import AUDIT_MARKER, audit_key, short_sha  # type: ignore[import-not-found]
    from audit_log import code, encode  # type: ignore[import-not-found]
    from body_rules import lines_outside_fences  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    from _lib.agent_verdicts import TAG_BLOCK, Finding, findings  # type: ignore[no-redef]
    from _lib.audit import AUDIT_MARKER, audit_key, short_sha  # type: ignore[no-redef]
    from _lib.audit_log import code, encode  # type: ignore[no-redef]
    from _lib.body_rules import lines_outside_fences  # type: ignore[no-redef]

#: The two kinds of comment.
CONTEST = "contest"
RULING = "ruling"
#: The two rulings.
FOR_BUILDER = "builder"
UPHELD = "upheld"

#: How each `[block]` finding of a verdict stands, as the pull request's contests
#: and rulings leave it: the builder owes a fix; contested, it waits on the person's
#: ruling; ruled for the builder, the landing command lets it pass; upheld, the
#: builder fixes it.
TO_FIX = "to fix"
CONTESTED = "contested"
RULED_FOR_BUILDER = "ruled for the builder"
RULED_UPHELD = "upheld"

#: The version of the marker line's grammar; a later one reads as no marker.
_VERSION = 1
_MARKER_PREFIX = "pkit-judged-block"
_MARKER = re.compile(
    rf"<!--\s*{_MARKER_PREFIX}\s+v=(?P<v>[0-9]{{1,6}})"
    r"(?P<fields>(?:\s+[a-z][a-z0-9_]*=[^\s>]*)*)\s*-->"
)
_PAIR = re.compile(r"([a-z][a-z0-9_]*)=([^\s>]*)")
#: The writers the idempotency keys name.
_WRITERS = {CONTEST: "judged-block-contest", RULING: "judged-block-ruling"}
#: The accounts whose contest or ruling counts, besides this clone's own: those the
#: repository grants.
_TRUSTED = ("OWNER", "MEMBER", "COLLABORATOR")


@dataclass(frozen=True)
class JudgedBlock:
    """One judged block of one verdict: the reviewer, the head the verdict was
    given for, the line the finding judged and the finding's first line — what a
    contest and a ruling name it by (DEC-091 point 4)."""

    reviewer: str
    head: str
    line: str
    finding: str

    @classmethod
    def of(cls, reviewer: str, head: str, finding: Finding) -> JudgedBlock | None:
        """The judged block `finding` is, in a verdict of `reviewer` at `head`, or
        None where it is none."""
        if not finding.judged:
            return None
        return cls(reviewer, head, finding.judged, finding.first_line.strip())

    def same_finding(self, other: JudgedBlock) -> bool:
        """Whether `other` is this finding at any head: the same reviewer, line and
        first line, as a reviewer raises it again on a later head's verdict."""
        return (self.reviewer, self.line, self.finding) == (
            other.reviewer,
            other.line,
            other.finding,
        )


@dataclass(frozen=True)
class Said:
    """A contest or a ruling, as a comment on the pull request holds it. Two are the
    same only where the whole comment and its time are, so one posted again is
    another."""

    kind: str
    block: JudgedBlock
    reason: str
    #: `FOR_BUILDER` or `UPHELD` for a ruling; "" for a contest.
    ruling: str = ""
    posted: str = ""
    url: str = ""
    body: str = ""


def judged_blocks(reviewer: str, head: str, body: str) -> tuple[JudgedBlock, ...]:
    """Each judged block of the verdict `body` that `reviewer` gave at `head`, in
    the order written. One that two readings of the reviewer word alike is one block
    ([project-management:DEC-106-readings-of-one-reviewer] point 3)."""
    found = (JudgedBlock.of(reviewer, head, finding) for finding in findings(body))
    return tuple(dict.fromkeys(block for block in found if block is not None))


def render(kind: str, block: JudgedBlock, reason: str, ruling: str = "") -> tuple[str, str]:
    """The idempotency key and the body of the comment that contests `block`, or
    rules on its contest (`ruling` `FOR_BUILDER` or `UPHELD`), with `reason`."""
    if kind not in (CONTEST, RULING) or (kind == RULING) != (ruling in (FOR_BUILDER, UPHELD)):
        raise ValueError(f"a {kind!r} with the ruling {ruling!r} has no form")
    reason = reason.strip()
    key = audit_key(_WRITERS[kind], *_values(block), ruling, reason)
    if kind == CONTEST:
        headline = "Contest of a judged block (project-management DEC-091)."
        whose = "The builder's reason"
    else:
        said = "for the builder" if ruling == FOR_BUILDER else "upheld"
        headline = f"Ruling on a contest of a judged block: {said} (project-management DEC-091)."
        whose = "The person's reason"
    fields = {"kind": kind, **({"ruling": ruling} if ruling else {})}
    fields.update(zip(("reviewer", "head", "line", "finding"), _values(block), strict=True))
    fields["reason"] = reason
    marker = " ".join(f"{name}={encode(value)}" for name, value in fields.items())
    body = "\n".join(
        (
            AUDIT_MARKER,
            headline,
            "",
            f"Reviewer: {code(block.reviewer)}, verdict at {short_sha(block.head)}",
            f"Line judged: {block.line}",
            f"Finding: {block.finding}",
            f"{whose}: {reason}",
            "",
            f"<!-- {_MARKER_PREFIX} v={_VERSION} {marker} -->",
            key,
        )
    )
    return key, body


def _values(block: JudgedBlock) -> tuple[str, str, str, str]:
    return block.reviewer, block.head, block.line, block.finding


def read(comments: Iterable[object]) -> tuple[Said, ...]:
    """Every contest and ruling among a pull request's `comments` (`gh pr view
    --json comments`) that counts, in the order they were posted."""
    said: list[Said] = []
    for comment in comments:
        if not isinstance(comment, Mapping) or not _trusted(comment):
            continue
        found = _said(str(comment.get("body") or ""))
        if found is None:
            continue
        said.append(
            Said(
                found.kind,
                found.block,
                found.reason,
                found.ruling,
                posted=str(comment.get("createdAt") or ""),
                url=str(comment.get("url") or ""),
                body=str(comment.get("body") or ""),
            )
        )
    return tuple(sorted(said, key=lambda one: one.posted))


def _trusted(comment: Mapping[str, Any]) -> bool:
    return comment.get("authorAssociation") in _TRUSTED or comment.get("viewerDidAuthor") is True


def _said(body: str) -> Said | None:
    """The contest or ruling `body` records, or None: its first line must be the
    audit marker, and its last marker line outside a fence counts."""
    if body.split("\n", 1)[0].strip() != AUDIT_MARKER:
        return None
    values: dict[str, str] | None = None
    for line in lines_outside_fences(body):
        match = _MARKER.fullmatch(line.strip())
        if match is None:
            continue
        values = None
        if int(match["v"]) <= _VERSION:
            values = {name: unquote(value) for name, value in _PAIR.findall(match["fields"])}
    if values is None:
        return None
    kind, ruling = values.get("kind", ""), values.get("ruling", "")
    named = [values.get(name, "") for name in ("reviewer", "head", "line", "finding")]
    if kind not in (CONTEST, RULING) or not all(named):
        return None
    if (kind == RULING) != (ruling in (FOR_BUILDER, UPHELD)):
        return None
    return Said(
        kind, JudgedBlock(*named), values.get("reason", ""), ruling if kind == RULING else ""
    )


@dataclass(frozen=True)
class Standing:
    """One `[block]` finding of a verdict, and where the pull request's contests and
    rulings leave it: `state` is `TO_FIX`, `CONTESTED`, `RULED_FOR_BUILDER` or
    `RULED_UPHELD`; `said` is the ruling, else the contest, that set it."""

    finding: Finding
    state: str
    said: Said | None = None


def standing(reviewer: str, head: str, body: str, said: Sequence[Said]) -> tuple[Standing, ...]:
    """Each `[block]` finding of the verdict `body` that `reviewer` gave at `head`,
    with where `said`, the pull request's contests and rulings (`read`), leave it.

    A finding that is no judged block is to fix. A judged block takes the latest
    ruling that names it, else stands contested where a contest names it, else is
    to fix: a contest after an upheld ruling changes nothing, since only a block no
    ruling upheld may be contested (DEC-091 point 2)."""
    out: list[Standing] = []
    for finding in findings(body):
        if finding.tag != TAG_BLOCK:
            continue
        block = JudgedBlock.of(reviewer, head, finding)
        if block is None:
            out.append(Standing(finding, TO_FIX))
            continue
        rulings = [one for one in said if one.kind == RULING and one.block == block]
        contests = [one for one in said if one.kind == CONTEST and one.block == block]
        if rulings:
            ruling = rulings[-1]
            state = RULED_FOR_BUILDER if ruling.ruling == FOR_BUILDER else RULED_UPHELD
            out.append(Standing(finding, state, ruling))
        elif contests:
            out.append(Standing(finding, CONTESTED, contests[-1]))
        else:
            out.append(Standing(finding, TO_FIX))
    return tuple(out)
