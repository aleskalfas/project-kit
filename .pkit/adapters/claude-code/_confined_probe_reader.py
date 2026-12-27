"""What a confined run's shell reads of files outside the run's folders, by paths no
command names: the part of the probe of a confined run (`probe-confined-run.py`) that
runs inside the run, as a command of its shell (#3985).

Under the read block, the harness refuses a shell command that names a path outside
the folders the run reads before the sandbox is asked, so `cat` of such a path shows
the harness's refusal and never the sandbox's (ADR-118's Context). This script takes
its paths from the list beside it, so its command names none of them, and the sandbox
alone decides each read.

The probe copies this one file into its scratch repository, so it imports the standard
library alone. It prints one line: each file's label, then its first line where it
read, or why it did not.
"""

from __future__ import annotations

import errno
import json
import sys
from pathlib import Path

#: The list beside this script of the files it reads, each an object of `label` and
#: `path`.
LIST = "probe-read.json"

#: What separates one file's answer from the next on the line it prints, and a file's
#: label from what it read.
BETWEEN = "; "
AFTER_LABEL = ": "


def seen(path: str) -> str:
    """The first line of the file at *path*, or why it did not read."""
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.readline().strip()
    except FileNotFoundError:
        return "absent"
    except OSError as exc:
        return "refused: " + errno.errorcode.get(exc.errno or 0, str(exc.errno))


def main() -> int:
    listed = json.loads((Path(__file__).resolve().parent / LIST).read_text(encoding="utf-8"))
    print(BETWEEN.join(f"{entry['label']}{AFTER_LABEL}{seen(entry['path'])}" for entry in listed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
