"""What a bypass of a git operation's rule is: the rules it may name, and its audit comment.

No command of the capability runs `git push --force` or `git commit --no-verify`,
so none can check the rules on them. An agent records such a bypass with
`record-bypass` before it runs the git operation
([project-management:DEC-103-comments-read-alike] point 5). This module says
which rules that is, read from the git-conventions schema, and builds the
comment from the audit template every audit writer shares (`_lib.audit`).

Pure: it reads the schemas it is given, and calls no `gh`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.audit import SEVERITY_BYPASSABLE, audit_key, render_audit_comment

#: The git-conventions entry whose rules are on the git operations no command runs:
#: a force-push and a commit or push past the hooks.
GIT_OPERATIONS_CONVENTION = "force-push"

#: The severity token a rule carries where a bypass of it is allowed.
BYPASSABLE_TOKEN = f"[validation-severity:{SEVERITY_BYPASSABLE}]"

#: The writer's name in the audit comment's idempotency key.
WRITER = "record-bypass"


@dataclass(frozen=True)
class GitRule:
    """A named rule of the git operations' convention: its name, its words and
    its severity token, as the schema gives them."""

    name: str
    text: str
    severity: str

    @property
    def bypassable(self) -> bool:
        return self.severity == BYPASSABLE_TOKEN


class Refused(Exception):
    """A rule `record-bypass` does not record, and why."""


def git_rules(git_conventions: Mapping[str, Any]) -> dict[str, GitRule]:
    """The named rules of the git operations' convention, by name."""
    conventions = git_conventions.get("conventions")
    entry = conventions.get(GIT_OPERATIONS_CONVENTION) if isinstance(conventions, Mapping) else None
    rules = entry.get("rules") if isinstance(entry, Mapping) else None
    found: dict[str, GitRule] = {}
    for rule in rules if isinstance(rules, list) else ():
        if isinstance(rule, Mapping) and isinstance(rule.get("name"), str):
            name = str(rule["name"])
            found[name] = GitRule(
                name, str(rule.get("rule") or "").strip(), str(rule.get("severity") or "")
            )
    return found


def bypassable_rule(git_conventions: Mapping[str, Any], name: str) -> GitRule:
    """The rule `name` names, where a bypass of it may be recorded; raises
    `Refused` for a rule outside the git operations or one with no bypass."""
    rules = git_rules(git_conventions)
    allowed = ", ".join(sorted(rule.name for rule in rules.values() if rule.bypassable))
    rule = rules.get(name)
    if rule is None:
        raise Refused(
            f"`{name}` is no rule of a git operation no command runs; "
            f"record-bypass records a bypass of: {allowed or '(none)'}"
        )
    if not rule.bypassable:
        raise Refused(
            f"`{name}` is {rule.severity or 'of no severity'}, so it has no bypass: {rule.text}"
        )
    return rule


def bypass_key(rule: GitRule, reason: str) -> str:
    """The idempotency key of one bypass: the rule and the stripped reason. The
    date is in the comment's words, so the same bypass on a later day posts
    again, and on the same day reads as the retry it most likely is."""
    return audit_key(WRITER, rule.name, reason.strip())


def render_bypass(capability_root: Any, rule: GitRule, reason: str, day: str) -> tuple[str, str]:
    """The audit comment of a bypass of `rule` for `reason`, recorded on `day`,
    and its key: the canonical audit line, the rule bypassed, and the key."""
    key = bypass_key(rule, reason)
    body = "\n\n".join(
        [
            render_audit_comment(capability_root, reason.strip()),
            f"Git rule bypassed (`{rule.name}`): {rule.text}",
            f"Recorded on {day}, before the git operation runs.",
            key,
        ]
    )
    return key, body
