#!/usr/bin/env python3
"""software-engineering-python capability — interpreter: the interpreter the bundle's command
gives pyright, so pyright resolves the project's modules in the tree under check
([software-engineering-python:DEC-001-python-floor] point 3).

pyright runs the interpreter it is given with `-c <code>`, to ask it its import path and its
version. This script runs the project's interpreter, named by the variable
`SOFTWARE_ENGINEERING_PYTHON_INTERPRETER`, with the same arguments, and passes on what it
prints, its errors and its exit code. Where it prints the import path, a JSON object with a
`path` list, the list is replaced by the paths the variable
`SOFTWARE_ENGINEERING_PYTHON_SEARCH_PATHS` holds, a JSON list the command composed
(`_lib.search_paths`), in which each editable entry points at the tree under check.

Standard library only, on the bare `python3`, Python 3.9 or newer, as the command: it reaches
`_lib` from its own folder, which Python puts first on the import path. It reads and writes no
file.

Exit codes: the project's interpreter's.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

from _lib.search_paths import INTERPRETER, PATHS


def main() -> int:
    proc = subprocess.run(
        [os.environ[INTERPRETER], *sys.argv[1:]], capture_output=True, text=True, check=False
    )
    sys.stderr.write(proc.stderr)
    sys.stdout.write(_answered(proc.stdout) if proc.returncode == 0 else proc.stdout)
    return proc.returncode


def _answered(printed: str) -> str:
    """What the interpreter printed, its import path replaced where it printed one."""
    try:
        document = json.loads(printed)
    except ValueError:
        return printed
    if not isinstance(document, dict) or not isinstance(document.get("path"), list):
        return printed
    document["path"] = json.loads(os.environ[PATHS])
    return json.dumps(document)


if __name__ == "__main__":
    sys.exit(main())
