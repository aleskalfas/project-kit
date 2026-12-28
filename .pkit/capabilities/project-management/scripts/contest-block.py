#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — contest-block (verb-subject per DEC-020).

Post a builder's contest of a judged block on the pull request, with the
builder's reason, in the form [project-management:DEC-091-judged-blocks] point 4
gives. The contest holds the merge until the person who authorises it rules, with
`rule-contest`. `_lib/judged_block_verbs.py` has the flow and the exit codes.

    pkit project-management contest-block 496 --reviewer code-reviewer --reason "…"
"""

from __future__ import annotations

import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import bootstrap_gate, judged_blocks
from _lib.judged_block_verbs import run


def main(argv: list[str] | None = None) -> int:
    if not bootstrap_gate.enforce("contest-block", allow_help=True):
        return 2
    return run(judged_blocks.CONTEST, argv)


if __name__ == "__main__":
    sys.exit(main())
