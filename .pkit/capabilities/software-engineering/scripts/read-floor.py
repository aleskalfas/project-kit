#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""software-engineering capability — read-floor: the floor's project file, read from its
YAML and answered as JSON ([software-engineering:DEC-005-floor-of-checks] point 8).

The floor's check, `scripts/check.py`, runs under the bare `python3`, so that it keeps the
environment the person has active (`_lib`), and the standard library reads no YAML. So it
hands this command the file's text on standard input, once for the head's file and once
for the base's, and reads the answer it prints (`_lib.floor_file.parse`). The command reads
nothing but its standard input.

A query: read-only, offline, bounded. Its environment is uv's, which `pkit init`, `sync`,
`capabilities install` and `upgrade` prepare, so it needs `uv` on PATH.

Usage:
  pkit software-engineering read-floor --json < floor.yaml   the answer the check reads
  pkit software-engineering read-floor < floor.yaml          whether it reads, in one line

The answer is `{"floor": <the file's content>}`, or `{"problem": <why it cannot be read>}`
where the text is not YAML or holds a value JSON does not, such as a date.

Exit codes:
  0  answered
  2  usage error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from _lib import floor_yaml


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering read-floor",
        description=(
            "Read the floor's project file from its text on standard input, and answer it "
            "as JSON (software-engineering DEC-005 point 8). Read-only and offline."
        ),
    )
    parser.add_argument("--json", action="store_true", help="Print the answer the check reads.")
    args = parser.parse_args()
    try:
        text = sys.stdin.buffer.read().decode("utf-8")
    except UnicodeDecodeError as exc:
        answer = {"problem": f"it is not UTF-8 text: {exc.reason}, at byte {exc.start}"}
    else:
        answer = floor_yaml.answer(text)
    if args.json:
        print(json.dumps(answer, indent=2, sort_keys=True))
    elif "problem" in answer:
        print(f"unreadable: {answer['problem']}")
    else:
        print("read")
    return 0


if __name__ == "__main__":
    sys.exit(main())
