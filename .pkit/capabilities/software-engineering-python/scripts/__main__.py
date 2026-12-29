"""software-engineering-python capability — the project interpreter's entry on the bundle's
`scripts/` folder, which the command runs as `python -I <scripts> <entry>`: `count` for the
counter, `find` for the finder, `installed` for the records of the environment's packages, and
`toml` to read TOML. Run on a folder, Python puts the folder first on the import path, so the
scripts reach `_lib` by its name.

Exit codes:
  0  answered
  2  the argument names no entry
  3  asked for TOML, this Python has no reader of it
"""

from __future__ import annotations

import sys

import counter
import finder
from _lib import installed, toml_texts

ENTRIES = {
    "count": counter.main,
    "find": finder.main,
    "installed": installed.main,
    "toml": toml_texts.main,
}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in ENTRIES:
        print(f"usage: python -I <scripts> {{{'|'.join(ENTRIES)}}}", file=sys.stderr)
        return 2
    return ENTRIES[sys.argv[1]]()


sys.exit(main())
