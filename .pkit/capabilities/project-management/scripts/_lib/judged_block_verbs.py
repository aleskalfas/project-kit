"""The `contest-block` and `rule-contest` verbs: post a contest of a judged block, and
the person's ruling on it, on the pull request, in the form
[project-management:DEC-091-judged-blocks] point 4 gives (`_lib.judged_blocks`).

Both name the block the same way: the reviewer whose latest verdict holds it, and,
where that verdict holds more than one judged block, words of the finding's first
line. The verb reads the verdict from the pull request, so the head, the line and
the finding's first line it posts are the verdict's own, never retyped. Each runs
the membership gate (DEC-021) and the foreign-repo interlock (COR-039), as every
mutating verb does, and posts its comment once (`_lib.comment.post_audit_once`).

    contest-block <PR> --reviewer <name> [--finding <words>] --reason "<the builder's reason>"
    rule-contest  <PR> --reviewer <name> [--finding <words>] (--for-builder | --upheld)
                       --reason "<the person's reason>"

`contest-block` refuses a block a ruling upheld, at the verdict's head or any other,
matched by reviewer, line and first line, and one ruled for the builder at the
verdict's head: only a judged block no ruling decided may be contested (DEC-091
point 2). A block ruled for the builder and raised again at a later head is a new
finding, contested as any other (point 4). `rule-contest` refuses a block no contest
names, since the person rules on a contest (point 3), and is run only at the
person's word, with their reason (point 4).

Exit codes:
  0  posted, or already there (or a dry run printed it)
  1  refused: not a member, another repository, or nothing to contest or rule on
  2  usage error, or the pull request's comments could not be read
  3  the comment could not be posted
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from ruamel.yaml import YAML

try:
    import judged_blocks  # type: ignore[import-not-found]
    import session_guard  # type: ignore[import-not-found]
    from agent_verdicts import Verdict, marked_candidates  # type: ignore[import-not-found]
    from audit import short_sha  # type: ignore[import-not-found]
    from comment import post_audit_once, read_members  # type: ignore[import-not-found]
    from gh import gh_run, load_adopter_config  # type: ignore[import-not-found]
    from membership import (  # type: ignore[import-not-found]
        CAPABILITY_NAME,
        check_membership,
        resolve_capability_root,
        resolve_invoker_identity,
    )
except ImportError:  # pragma: no cover
    from _lib import judged_blocks, session_guard  # type: ignore[no-redef]
    from _lib.agent_verdicts import Verdict, marked_candidates  # type: ignore[no-redef]
    from _lib.audit import short_sha  # type: ignore[no-redef]
    from _lib.comment import post_audit_once, read_members  # type: ignore[no-redef]
    from _lib.gh import gh_run, load_adopter_config  # type: ignore[no-redef]
    from _lib.membership import (  # type: ignore[no-redef]
        CAPABILITY_NAME,
        check_membership,
        resolve_capability_root,
        resolve_invoker_identity,
    )

EXIT_POSTED = 0
EXIT_REFUSED = 1
EXIT_UNREADABLE = 2
EXIT_NOT_POSTED = 3

#: Each verb's name, by the kind of comment it posts.
VERBS = {judged_blocks.CONTEST: "contest-block", judged_blocks.RULING: "rule-contest"}


class _Refused(Exception):
    """A verb that cannot go on: its exit code and why."""

    def __init__(self, code: int, line: str) -> None:
        super().__init__(line)
        self.code = code
        self.line = line


def run(kind: str, argv: list[str] | None = None) -> int:
    """Run the verb that posts a comment of `kind` (`judged_blocks.CONTEST` or
    `RULING`) on `argv` (default: the command line); its exit code."""
    verb = VERBS[kind]
    args = _parser(kind).parse_args(argv)
    try:
        return _post(kind, args)
    except _Refused as refused:
        print(f"{verb}: {refused.line}", file=sys.stderr)
        return refused.code


def _parser(kind: str) -> argparse.ArgumentParser:
    contest = kind == judged_blocks.CONTEST
    parser = argparse.ArgumentParser(
        prog=VERBS[kind],
        description=(
            "Contest a judged block on a pull request, with the builder's reason "
            "(project-management DEC-091)."
            if contest
            else "Post the person's ruling on a contest of a judged block, on a pull request "
            "(project-management DEC-091)."
        ),
    )
    parser.add_argument("pr_number", type=int, help="The pull request's number.")
    parser.add_argument(
        "--reviewer",
        required=True,
        help="The reviewer whose latest verdict holds the judged block.",
    )
    parser.add_argument(
        "--finding",
        default=None,
        metavar="WORDS",
        help=(
            "Words of the judged block's first line, naming it where the verdict holds "
            "more than one."
        ),
    )
    parser.add_argument(
        "--reason",
        required=True,
        help=(
            "Why what the finding names does not break its line, word for word as the "
            "builder gave it."
            if contest
            else "The person's reason for the ruling, in their words."
        ),
    )
    if not contest:
        ruling = parser.add_mutually_exclusive_group(required=True)
        ruling.add_argument(
            "--for-builder",
            dest="ruling",
            action="store_const",
            const=judged_blocks.FOR_BUILDER,
            help="The finding passes: `land-work` lets it through, and only it.",
        )
        ruling.add_argument(
            "--upheld",
            dest="ruling",
            action="store_const",
            const=judged_blocks.UPHELD,
            help="The finding stands: the next fix round fixes it.",
        )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print the comment; post nothing.")
    session_guard.add_override_argument(parser)
    return parser


def _post(kind: str, args: argparse.Namespace) -> int:
    reason = str(args.reason).strip()
    if not reason:
        raise _Refused(EXIT_UNREADABLE, "--reason is empty: give the reason in words")
    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        raise _Refused(EXIT_UNREADABLE, f"the {CAPABILITY_NAME} capability was not found")
    config = load_adopter_config(capability_root)
    membership = check_membership(
        read_members(capability_root, YAML(typ="safe")), resolve_invoker_identity(config=config)
    )
    if not membership.allowed:
        raise _Refused(EXIT_REFUSED, membership.refusal_message)
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return EXIT_REFUSED
    number = int(args.pr_number)
    comments = _comments(number, config)
    block = _block(number, str(args.reviewer).strip(), args.finding, comments)
    ruling = str(getattr(args, "ruling", "") or "")
    _may_post(kind, block, judged_blocks.read(comments))
    key, body = judged_blocks.render(kind, block, reason, ruling)
    said = "contest" if kind == judged_blocks.CONTEST else f"ruling ({_ruled(ruling)})"
    print(f"{VERBS[kind]}: PR #{number} — the {said} of {block.reviewer}'s judged block")
    print(f"  {block.finding}")
    if args.dry_run:
        print("(dry-run) would post:")
        for line in body.splitlines():
            print(f"  {line}")
        return EXIT_POSTED
    if not post_audit_once("pr", number, key, body, config, comments=comments, run=gh_run):
        raise _Refused(EXIT_NOT_POSTED, f"the {said} could not be posted on PR #{number}")
    print(f"{VERBS[kind]}: posted on PR #{number}")
    return EXIT_POSTED


def _ruled(ruling: str) -> str:
    return "for the builder" if ruling == judged_blocks.FOR_BUILDER else "upheld"


def _comments(number: int, config: dict) -> list[dict]:
    """The pull request's comments, or a refusal naming why they cannot be read:
    which verdict holds the block, and what was said of it, are read from them."""
    try:
        proc = gh_run(["gh", "pr", "view", str(number), "--json", "comments"], config, check=False)
    except OSError as exc:
        raise _Refused(EXIT_UNREADABLE, f"`gh` could not be run ({exc})") from exc
    if proc.returncode != 0:
        why = (proc.stderr or "").strip() or f"gh exited {proc.returncode}"
        raise _Refused(EXIT_UNREADABLE, f"PR #{number}'s comments could not be read: {why}")
    try:
        data = json.loads(proc.stdout)
    except ValueError as exc:
        raise _Refused(
            EXIT_UNREADABLE, f"PR #{number}'s comments: gh's answer is not JSON"
        ) from exc
    comments = data.get("comments") if isinstance(data, dict) else None
    if not isinstance(comments, list):
        raise _Refused(EXIT_UNREADABLE, f"PR #{number}'s comments: gh's answer holds none")
    return [comment for comment in comments if isinstance(comment, dict)]


def _block(
    number: int, reviewer: str, words: str | None, comments: list[dict]
) -> judged_blocks.JudgedBlock:
    """The judged block the verb names: in `reviewer`'s latest marked verdict, the one
    whose first line holds `words`, or the only one."""
    verdicts = [one for one in marked_candidates(comments) if one.reviewer == reviewer]
    if not verdicts:
        raise _Refused(EXIT_REFUSED, f"PR #{number} holds no verdict of {reviewer}")
    if len(verdicts) > 1:
        raise _Refused(
            EXIT_REFUSED,
            f"PR #{number} holds a verdict of {reviewer} on both review paths, so which "
            "one holds the block cannot be told",
        )
    verdict: Verdict = verdicts[0]
    if not verdict.sha:
        raise _Refused(
            EXIT_REFUSED,
            f"{reviewer}'s verdict on PR #{number} names no head, so no contest or ruling "
            "can name the verdict's head",
        )
    blocks = judged_blocks.judged_blocks(reviewer, verdict.sha, verdict.body)
    named = [block for block in blocks if not words or words in block.finding]
    if len(named) == 1:
        return named[0]
    listed = "".join(f"\n  {block.finding}" for block in blocks)
    if not blocks:
        raise _Refused(
            EXIT_REFUSED,
            f"{reviewer}'s latest verdict on PR #{number} holds no judged block, written "
            "`[block] (judged: <the line>)`; only a judged block may be contested",
        )
    if not named:
        raise _Refused(
            EXIT_REFUSED,
            f"no judged block of {reviewer}'s latest verdict holds {words!r}; it holds:{listed}",
        )
    raise _Refused(
        EXIT_REFUSED,
        f"{reviewer}'s latest verdict holds {len(named)} judged blocks"
        f"{f' with {words!r}' if words else ''}: name one with --finding <words>:{listed}",
    )


def _may_post(
    kind: str, block: judged_blocks.JudgedBlock, said: tuple[judged_blocks.Said, ...]
) -> None:
    """Refuse a contest of a block a ruling decided at the verdict's head, or upheld at
    any head, and a ruling on a block no contest names (DEC-091 points 2 and 3)."""
    rulings = [
        one
        for one in said
        if one.kind == judged_blocks.RULING
        and (
            one.block == block
            or (one.ruling == judged_blocks.UPHELD and one.block.same_finding(block))
        )
    ]
    if kind == judged_blocks.CONTEST and rulings:
        ruling = rulings[-1]
        where = f"; {ruling.url}" if ruling.url else ""
        raise _Refused(
            EXIT_REFUSED,
            f"the person already ruled on this block ({_ruled(ruling.ruling)}, on "
            f"{ruling.block.reviewer}'s verdict at {short_sha(ruling.block.head)}{where}), "
            "so it cannot be contested",
        )
    contested = any(one.kind == judged_blocks.CONTEST and one.block == block for one in said)
    if kind == judged_blocks.RULING and not contested:
        raise _Refused(
            EXIT_REFUSED,
            "no contest of this block is on the pull request, and the person rules on a "
            "contest: post it first with `contest-block`",
        )
