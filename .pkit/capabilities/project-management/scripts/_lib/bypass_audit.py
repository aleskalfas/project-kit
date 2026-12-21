"""The bypass of a rule a command checks, recorded before the change it guards.

Where a command checks a rule at `bypassable-with-audit`, an agent overrides it
only through that command's bypass flag
([project-management:DEC-103-comments-read-alike] point 5, DEC-046 point 1), and
the command posts the audit comment before it writes, or, for a new issue, as
its first write after filing (DEC-014). This module is
the one home of that comment for the commands that check such a rule while they
write an issue or open a pull request: `open-pr`, `create-issue` and
`edit-issue`.

The comment is the canonical line `_lib.audit.render_audit_comment` builds from
the schema's template (DEC-049 point 4), a sentence on what was bypassed, a line
for each finding passed, and the act's idempotency key, so a retry of the same
bypass posts nothing new (`_lib.comment.post_audit_once`). At
`audit.projection: off` nothing is posted, as for every audit comment.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import audit
from _lib.comment import post_audit_once

#: One finding as the checks give it: its severity, its label, and what is wrong.
Finding = tuple[str, str, str]

#: The severity a bypass flag clears, and the one it never does.
BYPASSABLE = audit.SEVERITY_BYPASSABLE
HARD_REJECT = "hard-reject"
BLOCKING = (HARD_REJECT, BYPASSABLE)


def reason(given: str | None) -> str:
    """The reason a bypass flag carries, stripped; empty where none was given, which
    bypasses nothing."""
    return (given or "").strip()


def split(findings: Iterable[Finding], why: str) -> tuple[list[Finding], list[Finding]]:
    """The blocking findings that still refuse, and those the bypass reason ``why``
    clears: each `bypassable-with-audit` finding, where ``why`` is not empty. A
    `hard-reject` finding always refuses here; `--force`, where a command takes it,
    is that finding's override (DEC-046 point 2)."""
    blocking = [finding for finding in findings if finding[0] in BLOCKING]
    if not why:
        return blocking, []
    return (
        [finding for finding in blocking if finding[0] != BYPASSABLE],
        [finding for finding in blocking if finding[0] == BYPASSABLE],
    )


def comment(
    capability_root: Path | None,
    *,
    writer: str,
    why: str,
    act: str,
    findings: Iterable[Finding] = (),
) -> tuple[str, str]:
    """The audit comment of one bypass, and its key: the canonical line for ``why``,
    the sentence ``act`` says of what was bypassed, a line for each finding passed,
    and the key. ``writer`` names the command and its rule in the key."""
    lines = [f"- [{severity}] {label}: {detail}" for severity, label, detail in findings]
    key = audit.audit_key(writer, why, act, *lines)
    parts = [audit.render_audit_comment(capability_root, why), act]
    if lines:
        parts.append("\n".join(lines))
    parts.append(key)
    return key, "\n\n".join(parts)


@dataclass(frozen=True)
class Bypass:
    """The bypassable findings one flag of a command clears: the ``flag``, the
    reason it carries, empty where it was not given, the ``writer`` its audit
    comment's key names, and the ``findings``."""

    flag: str
    why: str
    writer: str
    findings: tuple[Finding, ...]


def refusal_lines(unbypassed: Iterable[Bypass], *, target: str) -> list[str]:
    """The lines of a refusal for each bypass whose flag gave no reason: its
    findings, and the flag that writes past them, whose reason is posted on
    ``target``, such as `the issue`, before the change."""
    lines = ["[refused] validation surfaced bypassable-with-audit findings:"]
    for bypass in unbypassed:
        lines += [
            f"  - [{severity}] {label}: {detail}" for severity, label, detail in bypass.findings
        ]
        lines.append(
            f'  → on the person\'s word, pass {bypass.flag} "<reason>" to write anyway: the '
            f"reason is posted on {target} as an audit comment first."
        )
    return lines


def post_bypass(
    capability_root: Path | None,
    config: dict[str, Any],
    subject: str,
    number: int | None,
    bypass: Bypass,
    *,
    act: str,
) -> bool:
    """Post the audit comment of ``bypass`` on ``subject`` ``number``, as `post` does."""
    return post(
        capability_root,
        config,
        subject,
        number,
        writer=bypass.writer,
        why=bypass.why,
        act=act,
        findings=bypass.findings,
    )


def post(
    capability_root: Path | None,
    config: dict[str, Any],
    subject: str,
    number: int | None,
    *,
    writer: str,
    why: str,
    act: str,
    findings: Iterable[Finding] = (),
) -> bool:
    """Post the bypass's audit comment on ``subject`` (`"issue"` or `"pr"`)
    ``number`` once. True where it is posted, was already there, or the projection
    is `off`; False where the post failed or ``number`` is unknown, and the caller
    then writes nothing."""
    if audit.audit_projection(config) == audit.PROJECTION_OFF:
        return True
    key, text = comment(capability_root, writer=writer, why=why, act=act, findings=findings)
    return post_audit_once(subject, number, key, text, config)
