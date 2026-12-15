#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — rule-contest (verb-subject per DEC-020).

Post the person's ruling on a contest of a judged block on the pull request,
upheld or for the builder, with their reason, in the form
[project-management:DEC-091-judged-blocks] point 4 gives. Run it only at the
person's word. Ruled for the builder, `land-work` lets that finding pass; upheld,
the next fix round fixes it. `_lib/judged_block_verbs.py` has the flow and the exit
codes.

    pkit project-management rule-contest 496 --reviewer code-reviewer --for-builder --reason "…"
"""

from __future__ import annotations

import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import bootstrap_gate, judged_blocks
from _lib.judged_block_verbs import run


def main(argv: list[str] | None = None) -> int:
    if not bootstrap_gate.enforce("rule-contest", allow_help=True):
        return 2
    return run(judged_blocks.RULING, argv)


if __name__ == "__main__":
    sys.exit(main())
