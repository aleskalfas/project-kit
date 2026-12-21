"""What the probe of the sign-in (`probe-sign-in.py`) prints and keeps: its facts, with
every real sign-in value it knows of replaced and the home folder shown as `~`.
"""

from __future__ import annotations

import contextlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

Fact = tuple[str, str, str]


class Redactor:
    """Replaces each real sign-in value the probe knows of in what it prints or keeps,
    a stop behind its rule that no real value is printed."""

    def __init__(self, person: dict[str, str], names: tuple[str, ...], real_file: Path | None):
        values = [person[name] for name in names if len(person.get(name, "")) >= 8]
        if real_file is not None:
            with contextlib.suppress(OSError, ValueError):
                values += _strings(json.loads(real_file.read_text(encoding="utf-8")))
        self.values = sorted(set(values), key=len, reverse=True)

    def __call__(self, text: str) -> str:
        for value in self.values:
            text = text.replace(value, "<redacted>")
        return text


def _strings(value: Any) -> list[str]:
    """The long strings a JSON value holds, which a credentials file's secrets are."""
    if isinstance(value, str):
        return [value] if len(value) >= 16 else []
    if isinstance(value, dict):
        return [text for item in value.values() for text in _strings(item)]
    if isinstance(value, list):
        return [text for item in value for text in _strings(item)]
    return []


def shown_home(text: str) -> str:
    return text.replace(str(Path.home()), "~")


def print_facts(facts: list[Fact], redact: Callable[[str], str]) -> None:
    for status, name, seen in facts:
        print(redact(shown_home(f"{status:<8}  {name}" + (f"\n          {seen}" if seen else ""))))
