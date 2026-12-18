"""The base of a pull request for an issue that names an integration branch.

An issue whose body carries an `Integration: integration/<slug>` marker opens
its pull request against that branch (DEC-013, `git-conventions.yaml`'s
`pr_target_rule`). A pull request to any other base for such an issue is
refused at bypassable-with-audit: the command's bypass flag opens it anyway,
on the person's word, and the reason is posted on each such issue as an audit
comment before the pull request opens
([project-management:DEC-103-comments-read-alike] point 5). A marker that
names no branch in that form is refused whatever the bypass says: the base it
asks for cannot be told, so it is never guessed.

This module finds both and words their refusals and the audit comment's
sentence; the command prints the lines and posts the comment through
`_lib.bypass_audit`.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.lifecycle_inference import integration_slug, malformed_integration_marker

#: The writer of the audit comment a pull request to a base other than its integration
#: branch posts, for an issue that names that branch, as its key names it.
AUDIT_WRITER = "open-pr-integration-base"


def off_branch(
    closing_records: Mapping[int, Mapping[str, Any]], base: str
) -> list[tuple[int, str]]:
    """Each closing issue, with its branch's slug, whose body names an integration
    branch other than ``base``, the branch the pull request opens against (DEC-013)."""
    return [
        (number, slug)
        for number, record in closing_records.items()
        if (slug := integration_slug(str(record.get("body") or "")))
        and base != f"integration/{slug}"
    ]


def unreadable(closing_records: Mapping[int, Mapping[str, Any]]) -> list[tuple[int, str]]:
    """Each closing issue, with the line, whose body starts with an `Integration:`
    marker that names no branch in the `integration/<slug>` form: the base it asks
    for cannot be told, so it is never guessed."""
    return [
        (number, line)
        for number, record in closing_records.items()
        if (line := malformed_integration_marker(str(record.get("body") or "")))
    ]


def unreadable_refusal(command: str, found: list[tuple[int, str]]) -> list[str]:
    """The lines of ``command``'s refusal of the closing issues ``unreadable`` found."""
    lines = [
        f"[refused] {command}: a closing issue's `Integration:` marker names no integration "
        "branch in the form `Integration: integration/<slug>`, so the base its pull request "
        "must open against cannot be told (DEC-013):"
    ]
    lines += [f"  - #{number} starts with `{line}`" for number, line in found]
    lines.append(
        f"  → correct the marker with `edit-issue`, or remove it on the person's word, then "
        f"run {command} again; --bypass does not open it."
    )
    return lines


def off_branch_refusal(command: str, found: list[tuple[int, str]], base: str) -> list[str]:
    """The lines of ``command``'s refusal of a pull request to ``base`` for the closing
    issues ``off_branch`` found."""
    lines = [
        f"[refused] {command}: a pull request to `{base}` for an issue that names an "
        "integration branch opens against that branch (DEC-013; bypassable-with-audit):"
    ]
    lines += [
        f"  - #{number} carries `Integration: integration/{slug}`, so its pull request "
        f"opens against `integration/{slug}`"
        for number, slug in found
    ]
    lines.append(
        "  → open it against its integration branch (leave --base out), or, on the person's "
        'word, pass --bypass "<reason>": the reason is posted on each issue above as an audit '
        "comment before the pull request opens."
    )
    return lines


def audit_act(number: int, slug: str, *, branch: str, base: str) -> str:
    """The sentence the audit comment says of a pull request from ``branch`` opened
    against ``base`` while issue ``number`` names ``integration/<slug>``."""
    return (
        f"A pull request from `{branch}` for #{number} opens against `{base}`, not "
        f"`integration/{slug}`, while #{number} carries `Integration: integration/{slug}` "
        "(DEC-013)."
    )
