#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""visual-communication capability — place-libraries: move each library folder of the earlier
layout, `libraries/<name>/<version>/`, to its place (DEC-084 point 7).

The capability's migration runs it once, as a project upgrades to the layout by owner and kind.
A person runs it where such a folder comes in later, such as from a branch made before the
upgrade: every command names a version folder that lies at no library's place, and reads none.

It acts only on a positive sign: a folder at the top of the library folder that the list names
as a library, and that holds version folders. It moves each version folder whole, by a rename,
to its place, a library's versions one by one and a brand's base first, and writes no byte of a
library version, a piece, a lock, the list or a name, so every piece draws as before. A shipped
library goes to the place its record of releases names; a project's library of name `<n>` to
`<n>/<kind word>`; a brand whose base is not shipped under its base's owner,
`<base owner>/<n>/brand`. It deletes nothing, and leaves where it lies, saying why, a folder it
cannot place: a reserved name and every brand built on it, a brand whose versions name
different bases or whose base the location lacks, a shipped library the installed capability
no longer ships, and a version found both at the top and at its place. A run cut short
finishes on the next, and a second run changes nothing.

It reads the location the configuration records, or `visual/` where it records none, and
records nothing.

Usage:
  pkit visual place-libraries

Exit codes:
  0  moved what it could place, or found nothing to move
  1  the location cannot be read, or a move failed: it names the folder, and every move
     before it stays made, so a run again finishes the rest
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import location, placing
from _lib.root import CONFIG, project_root

#: What a run says where nothing lies in the earlier layout.
NOTHING = "nothing to move: every library listed lies at its place"


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual place-libraries",
        description="Move each library folder of the earlier layout to its place.",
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
        planned = placing.plan(root, found.path)
        said = placing.write(root, planned)
    except (location.LocationRefused, location.GitFailed, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for line in said or [NOTHING]:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
