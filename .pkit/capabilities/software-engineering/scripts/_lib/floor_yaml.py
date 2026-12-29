"""The floor's project file read from its YAML ([software-engineering:DEC-005-floor-of-checks]
point 8).

The file is YAML, read by `_lib.plain_yaml`, which needs a package beyond the standard
library. So only the scripts that bring that package in an environment of their own, through
a `uv run --script` shebang, import this module: `read-floor`, which answers the file as
JSON, and the validator, `check-settings`. The floor's check runs under the bare `python3`,
which keeps the environment the person has active (`_lib`), so it reads the file through
`read-floor`.

`answer` gives the file's content in the forms JSON holds, under `floor`, or why it cannot
be read, under `problem`. `_lib.floor_file.from_answer` reads either.
"""

from __future__ import annotations

from typing import Any

from _lib import plain_yaml


def answer(text: str) -> dict[str, Any]:
    """`{"floor": <the content>}`, or `{"problem": <why it cannot be read>}`."""
    try:
        return {"floor": plain_yaml.content(text)}
    except plain_yaml.Unreadable as exc:
        return {"problem": str(exc)}
