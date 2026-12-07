#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""visual-communication capability — owners: list the location's owners as a tree (DEC-084
point 6).

It lists every owner of the library folder, nested ones under their parents, each with its
libraries by kind word: each library's name and place, its versions, the newest first, each
released or not, and, for a brand, the base its versions name (`_lib/owners.py`). Before the
tree, it names each library version that lies at no place, which no command reads.

It reads the location the configuration records, or `visual/` where it records none, and
writes nothing.

Usage:
  pkit visual owners

Exit codes:
  0  listed the owners, or found no visual work
  1  the location cannot be read
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import libraries, location, owners
from _lib.root import CONFIG, project_root


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual owners",
        description="List the location's owners as a tree, with their libraries.",
    )
    parser.parse_args()
    root = project_root()
    try:
        found = location.for_reading(root)
        if found is None:
            print(
                f"No visual work: {CONFIG} records no location, and `{location.DEFAULT}/` holds "
                f"none."
            )
            return 0
        held = libraries.Held(root, found.path)
        lines = [*libraries.unplaced_said(held), *owners.tree(held)]
    except (location.LocationRefused, location.GitFailed) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
