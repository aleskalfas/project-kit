"""software-engineering-python capability — the project interpreter's entry on the bundle's
`scripts/` folder, which the command runs as `python -I <scripts> count` for the counter or
`python -I <scripts> find` for the finder. Run on a folder, Python puts the folder first on
the import path, so the scripts reach `_lib` by its name.

Exit codes:
  0  answered
  2  the argument names neither entry
"""

from __future__ import annotations

import sys

import counter
import finder

ENTRIES = {"count": counter.main, "find": finder.main}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in ENTRIES:
        print(f"usage: python -I <scripts> {{{'|'.join(ENTRIES)}}}", file=sys.stderr)
        return 2
    return ENTRIES[sys.argv[1]]()


sys.exit(main())
