#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "jsonschema>=4.20",
#   "ruamel.yaml>=0.18",
# ]
# ///
"""software-engineering capability — read-libraries: the table of a project's libraries, read
from its YAML, held to its schema and answered as JSON
([software-engineering:DEC-016-technology-choices] point 1).

The check of libraries, `scripts/check-libraries.py`, runs under the bare `python3`, whose
standard library reads no YAML, so it hands this command the table's text on standard input
(`_lib.libraries_table`). The command reads nothing but its standard input and the schema.

A query: read-only, offline, bounded. Its environment is uv's, which `pkit init`, `sync`,
`capabilities install` and `upgrade` prepare, so it needs `uv` on PATH.

Usage:
  pkit software-engineering read-libraries --json < table.yaml   the answer the check reads
  pkit software-engineering read-libraries < table.yaml          whether it reads, in one line

The answer is `{"libraries": <the table's lines>}`, or `{"problem": <why it cannot be read>}`.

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

from _lib import libraries_yaml


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering read-libraries",
        description=(
            "Read the table of a project's libraries from its text on standard input, hold it "
            "to its schema, and answer it as JSON (software-engineering DEC-016 point 1). "
            "Read-only and offline."
        ),
        epilog="example: pkit software-engineering read-libraries < docs/libraries.yaml",
    )
    parser.add_argument("--json", action="store_true", help="Print the answer the check reads.")
    args = parser.parse_args()
    try:
        answer = libraries_yaml.answer(sys.stdin.buffer.read().decode("utf-8"))
    except UnicodeDecodeError as exc:
        answer = {"problem": f"it is not UTF-8 text: {exc.reason}, at byte {exc.start}"}
    if args.json:
        print(json.dumps(answer, indent=2, sort_keys=True))
    elif "problem" in answer:
        print(f"unreadable: {answer['problem']}")
    else:
        print(f"read: {len(answer['libraries'])} line(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
