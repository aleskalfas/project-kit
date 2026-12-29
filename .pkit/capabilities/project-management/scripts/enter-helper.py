#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — enter-helper (DEC-082 points 2 and 7).

A lead's helper takes a share of the lead's slots. The lead enters the helper before it
dispatches it, and this command holds the share in the register of the clone's runs until
the entry ends ([pkit:ADR-100] point 8, `_lib/register`).

- **Within the free slots.** It reads the pace that binds in this clone, counts the slots
  held, and refuses a share past those free.
- **The entry's name** is all it prints on standard output. The lead puts it in the
  helper's brief beside the share, and the helper passes it to each command it calls, as
  `--helper`: `review-pr`, `land-work` and `fix-drift`. What they start then runs within the share.
- **Its end.** The lead ends the entry as the helper returns, with `end-helper`. The end
  of the lead's session ends it too, where the session's process can be read. Where it
  cannot, as inside a sandbox, the entry stands until then ([pkit:ADR-125] point 3).

Only the agent's call is entered. Where the command finds no session of the project's
harness, no command can hold the helper's runs to its share, so nothing is entered and the
agent keeps its own count.

Each hold it finds as it counts is listed apart, with its way out.

Usage:
  pkit pm enter-helper "<what you call the helper>" --share <N>

Exit codes:
  0  entered: its name is on standard output
  1  refused: membership, a seat that cannot be confirmed, or a register that cannot be
     read or written
  2  usage error: the capability is not found or not bootstrapped, or the arguments
  3  not entered: no session of the project's harness runs this command
  4  not entered: fewer slots are free than the share
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    agent_call,
    backbone,
    bootstrap_gate,
    clone_pace,
    instance_claims,
    processes,
    register,
    register_files,
    register_lines,
    session_guard,
    state_issues,
    topology,
)
from _lib.gh import load_adopter_config
from _lib.members_file import read_members
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)

VERB = "enter-helper"

NO_SESSION = 3
NOT_FREE = 4


def main() -> int:
    parser = _arguments()
    args = parser.parse_args()
    called = args.called.strip()
    if not called:
        parser.error("name what you call the helper, such as the Task it works on.")
    if args.share < 1:
        parser.error("--share is a whole number of at least 1.")
    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("enter-helper", capability_root=capability_root):
        return 2
    config = load_adopter_config(capability_root)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(read_members(capability_root), invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1
    return enter(
        capability_root,
        called,
        share=args.share,
        login=invoker.github_login,
        login_cause=invoker.unresolved_cause,
        gh=state_issues.runner(config),
    )


def _arguments() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Enter a helper in the register of this clone's runs with its share of the free "
            "slots, before you dispatch it (DEC-082 point 2). Prints the entry's name. "
            'Example: pkit pm enter-helper "the review of #12" --share 2'
        ),
    )
    parser.add_argument("called", help="What you call the helper, as a hold on it is listed.")
    parser.add_argument(
        "--share",
        type=int,
        required=True,
        metavar="N",
        help="The slots the helper and all it starts run within.",
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    session_guard.add_override_argument(parser)
    return parser


def enter(
    capability_root: Path,
    called: str,
    *,
    share: int,
    login: str | None,
    gh: state_issues.Gh,
    login_cause: str | None = None,
    run: Callable[..., Any] = backbone.run,
    git: topology.Git | None = None,
    versions: Any = None,
) -> int:
    """Enter the helper where this is the agent's call and its share is free. Returns the
    exit code."""
    session = processes.session(run=run)
    if not session.found:
        _say(
            f"[not entered] {VERB}: {session.why}, so no command can hold the helper to its "
            "share. Count the share yourself, and pass each command its free slots as "
            "`--parallel` (DEC-082 point 7)."
        )
        return NO_SESSION
    try:
        binding = clone_pace.read(
            capability_root,
            gh=gh,
            login=login,
            login_cause=login_cause,
            run=run,
            git=git,
            versions=versions,
        )
    except instance_claims.Unconfirmed as exc:
        _say(f"[refused] {VERB}: {exc} Nothing was entered.")
        return 1
    for warning in agent_call.pace_warnings(binding):
        _say(f"warn: {warning}")
    folder = register.folder_of(capability_root)
    pace = binding.pace.slots
    try:
        entry, count = register.enter_helper(
            folder, called, share=share, pace=pace, session=session, run=run
        )
    except register.Full as full:
        _say(
            f"[not entered] {VERB}: a share of {share} does not fit {binding.said()}: "
            f"{register_lines.taken(full.count, pace)}."
        )
        _say(*register_lines.apart(full.count, folder))
        return NOT_FREE
    except register_files.Unsafe as exc:
        _say(f"[refused] {VERB}: the register of this clone's runs cannot be read: {exc}.")
        return 1
    _say(*register_lines.apart(count, folder))
    print(entry.name)
    _say(
        f"entered with a share of {share}, at {binding.said()}. Put this name and the share in "
        f"the helper's brief, and end it as the helper returns: `{register_lines.END_HELPER} "
        f"{entry.name}`."
    )
    if session.process is None:
        _say(
            f"The entry does not end with this session, whose process has no name here "
            f"({session.process_why}), so it stands until you end it."
        )
    return 0


def _say(*lines: str) -> None:
    for line in lines:
        print(line, file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
