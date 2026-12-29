"""Both interpreters: TOML texts read whole, by Python's own reader, which Python has from 3.11.

The command reads them itself where its interpreter has the reader, and otherwise has the
project's interpreter read them, as `python -I <scripts> toml`, which takes `{"texts": {file:
text}}` on standard input and prints what `read` gives.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import sys
from collections.abc import Mapping
from typing import Any

#: The reader, by its name, since the Python these scripts are checked for has none.
READER = "tomllib"

#: The exit code of an interpreter that has no reader.
NO_READER = 3


def available() -> bool:
    """Whether this interpreter reads TOML."""
    return importlib.util.find_spec(READER) is not None


def read(texts: Mapping[str, str]) -> dict[str, dict[str, Any]]:
    """For each file, its `document`, or the `problem` that keeps it from being read."""
    reader = importlib.import_module(READER)
    found: dict[str, dict[str, Any]] = {}
    for file, text in texts.items():
        try:
            found[file] = {"document": reader.loads(text)}
        except ValueError as exc:
            found[file] = {"problem": f"it is not TOML: {exc}"}
    return found


def main() -> int:
    if not available():
        print("reading TOML needs Python 3.11 or newer", file=sys.stderr)
        return NO_READER
    # A date is the one value of TOML that JSON has no form for.
    print(json.dumps(read(json.loads(sys.stdin.read())["texts"]), default=str))
    return 0
