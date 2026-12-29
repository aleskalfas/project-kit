"""The table of a project's libraries read from its YAML and held to its schema
([software-engineering:DEC-016-technology-choices] point 1). It needs packages beyond the
standard library, so only `read-libraries`, which brings them, imports it (`_lib`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import best_match

from _lib import plain_yaml

SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "libraries.schema.json"


def answer(text: str) -> dict[str, Any]:
    """`{"libraries": <the lines>}`, or `{"problem": <why the table cannot be read>}`."""
    try:
        content = plain_yaml.content(text)
    except plain_yaml.Unreadable as exc:
        return {"problem": str(exc)}
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    error = best_match(Draft202012Validator(schema).iter_errors(content))
    if error is not None:
        where = "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in error.absolute_path)
        return {"problem": f"`{where.lstrip('.') or 'the file'}`: {error.message[:300]}"}
    return {"libraries": content["libraries"]}
