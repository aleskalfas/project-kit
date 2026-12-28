#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — record-bypass (verb-subject per DEC-020).

Record, before it runs, the bypass of a rule on a git operation no command of
the capability runs: a force-push to a feature branch after a person's review,
or `git commit --no-verify` without the person's authorisation
([project-management:DEC-103-comments-read-alike] point 5). It posts the audit
comment on the issue or pull request, through the audit writer every audited
mutation shares, and the agent runs the git operation only once it is posted.
It records and checks nothing else, and runs no git operation.

    pkit pm record-bypass 496 --rule force-push.after-review --reason "…" --yes

`--rule` names a rule of git-conventions.yaml's `force-push` entry whose
severity is `bypassable-with-audit` (`_lib/git_bypass.py`). Each run runs the
membership gate (DEC-021) and the foreign-repo interlock (COR-039), as every
mutating verb does, and posts its comment once: run again with the same rule and
reason the same day, the comment is found and not posted twice. At
`audit.projection: off` it posts none (DEC-049 point 2), and says so, once the
gate and the interlock have passed and the issue or pull request was read.

Exit codes:
  0  posted, or already there, or nothing posted at `audit.projection: off`
     (or a dry run printed it, or the prompt was declined)
  1  refused: not a member, another repository, or a rule it does not record
  2  usage error: an empty reason, no capability, or the issue cannot be read
  3  the comment could not be posted
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import bootstrap_gate, git_bypass, session_guard
from _lib.audit import PROJECTION_OFF, audit_projection
from _lib.comment import post_audit_once, read_members
from _lib.gh import gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

VERB = "record-bypass"

EXIT_POSTED = 0
EXIT_REFUSED = 1
EXIT_USAGE = 2
EXIT_NOT_POSTED = 3


class _Stopped(Exception):
    """A run that cannot go on: its exit code and why."""

    def __init__(self, code: int, line: str) -> None:
        super().__init__(line)
        self.code = code
        self.line = line


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"{VERB}: the {CAPABILITY_NAME} capability was not found", file=sys.stderr)
        return EXIT_USAGE
    if not bootstrap_gate.enforce("record-bypass", capability_root=capability_root):
        return EXIT_USAGE
    try:
        return _record(args, capability_root)
    except _Stopped as stopped:
        print(f"{VERB}: {stopped.line}", file=sys.stderr)
        return stopped.code


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=VERB,
        description=(
            "Record the bypass of a rule on a git operation no command runs, before "
            "it runs: post its audit comment on the issue or pull request "
            "(project-management DEC-103 point 5)."
        ),
    )
    parser.add_argument("number", type=int, help="The issue's or pull request's number.")
    parser.add_argument(
        "--rule",
        required=True,
        help="The rule bypassed, by its name in git-conventions.yaml's force-push entry.",
    )
    parser.add_argument("--reason", required=True, help="Why the rule is bypassed, in words.")
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print the comment; post nothing.")
    parser.add_argument("--yes", action="store_true", help="Skip the confirmation prompt.")
    session_guard.add_override_argument(parser)
    return parser


def _record(args: argparse.Namespace, capability_root: Path) -> int:
    reason = str(args.reason).strip()
    if not reason:
        raise _Stopped(EXIT_USAGE, "--reason is empty: give the reason in words")
    try:
        rule = git_bypass.bypassable_rule(_git_conventions(capability_root), args.rule)
    except git_bypass.Refused as refused:
        raise _Stopped(EXIT_REFUSED, str(refused)) from refused
    config = load_adopter_config(capability_root)
    membership = check_membership(
        read_members(capability_root, YAML(typ="safe")), resolve_invoker_identity(config=config)
    )
    if not membership.allowed:
        raise _Stopped(EXIT_REFUSED, membership.refusal_message)
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return EXIT_REFUSED
    number = int(args.number)
    subject = _subject(number, config)
    if audit_projection(config) == PROJECTION_OFF:
        print(
            f"{VERB}: audit.projection is off, so no audit comment is posted on "
            f"{_named(subject, number)} (DEC-049 point 2); the bypass of `{rule.name}` "
            "shows in this output only."
        )
        return EXIT_POSTED
    key, body = git_bypass.render_bypass(capability_root, rule, reason, _today())
    print(f"{VERB}: {_named(subject, number)} — the bypass of `{rule.name}`")
    if args.dry_run:
        print("(dry-run) would post:")
        for line in body.splitlines():
            print(f"  {line}")
        return EXIT_POSTED
    if not args.yes and sys.stdin.isatty():
        if input("Post the audit comment? [y/N] ").strip().lower() not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return EXIT_POSTED
    if not post_audit_once(subject, number, key, body, config, run=gh_run):
        raise _Stopped(
            EXIT_NOT_POSTED,
            f"the audit comment could not be posted on {_named(subject, number)}; "
            "do not run the git operation",
        )
    print(f"{VERB}: posted on {_named(subject, number)}; the git operation may run now")
    return EXIT_POSTED


def _git_conventions(capability_root: Path) -> dict:
    path = capability_root / "schemas" / "git-conventions.yaml"
    try:
        data = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError) as exc:
        raise _Stopped(EXIT_USAGE, f"{path} could not be read ({exc})") from exc
    return data if isinstance(data, dict) else {}


def _subject(number: int, config: dict) -> str:
    """`issue` or `pr`, as GitHub says `number` is, so the comment is posted on it.
    GitHub's issue record of a pull request carries a `pull_request` key."""
    what = f"#{number} could not be read"
    try:
        proc = gh_run(
            ["gh", "api", f"repos/{{owner}}/{{repo}}/issues/{number}"], config, check=False
        )
    except OSError as exc:
        raise _Stopped(EXIT_USAGE, f"{what}: `gh` could not be run ({exc})") from exc
    if proc.returncode != 0:
        why = (proc.stderr or "").strip() or f"gh exited {proc.returncode}"
        raise _Stopped(EXIT_USAGE, f"{what}: {why}")
    try:
        record = json.loads(proc.stdout or "")
    except ValueError as exc:
        raise _Stopped(EXIT_USAGE, f"{what}: GitHub's answer is not JSON") from exc
    if not isinstance(record, dict):
        raise _Stopped(EXIT_USAGE, f"{what}: GitHub's answer is no issue")
    return "pr" if record.get("pull_request") else "issue"


def _named(subject: str, number: int) -> str:
    return f"{'PR' if subject == 'pr' else 'issue'} #{number}"


def _today() -> str:
    return dt.date.today().isoformat()


if __name__ == "__main__":
    sys.exit(main())
