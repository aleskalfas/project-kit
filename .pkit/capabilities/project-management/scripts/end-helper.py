#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — end-helper (DEC-082 point 2).

Ends the entry a lead made for its helper with `enter-helper`, which frees the helper's
share of the slots ([pkit:ADR-100] point 8). The lead runs it as the helper returns. A
review or a drift run the helper left running counts against the pace from then on.

An entry that is there no more is no error: the end of its session may have ended it.

Usage:
  pkit pm end-helper <entry>

Exit codes:
  0  ended, or no entry stands under that name
  1  the register of this clone's runs could not be read or written
  2  usage error: the capability is not found or not bootstrapped, or a name of another form
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import bootstrap_gate, register, register_entries, register_files, session_guard
from _lib.membership import CAPABILITY_NAME, resolve_capability_root

VERB = "end-helper"


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "End a helper's entry as the helper returns, which frees its share of the slots "
            "(DEC-082 point 2). Example: pkit pm end-helper helper-0123456789ab"
        ),
    )
    parser.add_argument("entry", help="The entry's name, as `enter-helper` printed it.")
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=f"Default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/.",
    )
    session_guard.add_override_argument(parser)
    args = parser.parse_args()
    if not register_entries.is_helper(args.entry):
        parser.error("<entry> is no name `enter-helper` prints.")
    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2
    if not bootstrap_gate.enforce("end-helper", capability_root=capability_root):
        return 2
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1
    try:
        ended = register.end_helper(register.folder_of(capability_root), args.entry)
    except register_files.Unsafe as exc:
        print(f"error: {VERB}: nothing was ended: {exc}.", file=sys.stderr)
        return 1
    if ended:
        print(f"{VERB}: {args.entry} ended, and its share is free.")
    else:
        print(f"{VERB}: no entry stands as {args.entry}, so there is nothing to end.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
