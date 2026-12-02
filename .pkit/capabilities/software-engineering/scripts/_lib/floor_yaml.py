"""The floor's project file read from its YAML ([software-engineering:DEC-005-floor-of-checks]
point 8).

The file is YAML, read with ruamel.yaml's safe loader. So this module alone of `_lib` needs
a package beyond the standard library, and only the scripts that bring that package in an
environment of their own, through a `uv run --script` shebang, import it: `read-floor`,
which answers the file as JSON, and the validator, `check-settings`. The floor's check runs
under the bare `python3`, which keeps the environment the person has active (`_lib`), so it
reads the file through `read-floor`.

`answer` gives the file's content in the forms JSON holds, under `floor`, or why it cannot
be read, under `problem`. `_lib.floor_file.from_answer` reads either.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import MarkedYAMLError, YAMLError


class _NotPlain(Exception):
    pass


def answer(text: str) -> dict[str, Any]:
    """`{"floor": <the content>}`, or `{"problem": <why it cannot be read>}`."""
    try:
        document = YAML(typ="safe").load(text)
    except YAMLError as exc:
        return {"problem": f"it is not YAML: {_yaml_problem(exc)}"}
    try:
        return {"floor": _plain(document, "")}
    except _NotPlain as exc:
        return {"problem": str(exc)}


def _yaml_problem(exc: YAMLError) -> str:
    if isinstance(exc, MarkedYAMLError) and exc.problem and exc.problem_mark is not None:
        return f"{exc.problem}, at line {exc.problem_mark.line + 1}"
    return "it does not parse"


def _plain(value: Any, path: str) -> Any:
    """`value` in the forms JSON holds: a mapping with text keys, a list, a text, a whole or
    finite number, true, false or null. Any other, such as a date YAML reads from an
    unquoted value, raises `_NotPlain` naming where it stands, `path` from the file's top."""
    where = f"`{path}`" if path else "the file"
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise _NotPlain(f"{where} is not a finite number")
        return value
    if isinstance(value, list):
        return [_plain(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, Mapping):
        plain: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise _NotPlain(f"{where} has a key that is not a text: {key!r}")
            plain[key] = _plain(item, f"{path}.{key}" if path else key)
        return plain
    raise _NotPlain(
        f"{where} is a {type(value).__name__}, not a text, a number, a list or a mapping; "
        f"quote it to make it a text"
    )
