"""One part of what `pkit status` reads: its answer, or that it could not be told, and why.

A part that cannot be read never reads as empty. Each reader of the report hands its
part over as a `Part`, so the text and the document say the same of it.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Generic, TypeVar

import click
from ruamel.yaml import YAML
from ruamel.yaml.error import MarkedYAMLError

T = TypeVar("T")


class PartName(Enum):
    """The parts of the report, as the document names each."""

    VERSION = "version"
    UPGRADE = "upgrade"
    WORKSPACE = "workspace"
    SETTINGS = "settings"
    SKILLS = "skills"
    AGENTS = "agents"
    RULES_INDEX = "rules-index"
    AVAILABLE = "available-capabilities"
    INSTALLED = "installed-capabilities"
    SUGGESTIONS = "suggestions"
    DOCUMENTATION = "documentation"
    FRICTION = "friction"
    RULE_SETS = "rule-sets"
    CONNECTIONS = "connections"
    DATA_POINTS = "data-points"
    DECISIONS = "decisions"
    SKILL_DEFINITIONS = "skill-definitions"
    AGENT_DEFINITIONS = "agent-definitions"


@dataclass(frozen=True)
class Part(Generic[T]):
    """What was read of one part.

    `value` is None where nothing of it could be read. `untold` says what could not be
    told, and why: a part with a value may still hold a gap, such as one installed
    capability whose package does not read.
    """

    value: T | None
    untold: tuple[str, ...] = ()


def read_part(read: Callable[[], T], *, gaps: Iterable[str] = ()) -> Part[T]:
    """The part *read* gives, with the *gaps* its caller already knows of.

    A read that fails leaves the part without a value. The gaps then say why, where
    there are any, since what they name is what the read met; otherwise the failure does.
    """
    known = tuple(dict.fromkeys(gaps))
    try:
        return Part(read(), known)
    except Exception as exc:  # whatever a reader meets, the report says so and goes on
        return Part(None, known or (why(exc),))


def why(exc: BaseException) -> str:
    """What *exc* says, on one line."""
    if isinstance(exc, click.ClickException):
        text = exc.message
    elif isinstance(exc, OSError):
        text = exc.strerror or str(exc)
        if exc.filename is not None:
            text = f"{exc.filename}: {text}"
    elif isinstance(exc, MarkedYAMLError):
        marked: Any = exc
        line = f" at line {marked.problem_mark.line + 1}" if marked.problem_mark else ""
        text = f"it does not parse{line}: {marked.problem or marked.context or 'no YAML'}"
    elif isinstance(exc, json.JSONDecodeError):
        text = f"it does not parse at line {exc.lineno}: {exc.msg}"
    elif isinstance(exc, UnicodeDecodeError):
        text = "it is not UTF-8 text"
    else:
        text = f"{type(exc).__name__}: {exc}"
    return " ".join(text.split())


def unread_text(path: Path, shown: str) -> str | None:
    """Why the file at *path* does not read as text, naming it as *shown*; None where it
    does, or where there is none."""
    try:
        path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        return _unread(shown, exc)
    return None


def unread_mapping(path: Path, shown: str) -> str | None:
    """Why the YAML file at *path* does not read as a mapping, naming it as *shown*;
    None where it does, where it is empty, or where there is none."""
    yaml: Any = YAML(typ="safe")
    try:
        data: Any = yaml.load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except Exception as exc:  # YAML's readers raise more than YAMLError on some texts
        return _unread(shown, exc)
    if data is not None and not isinstance(data, dict):
        return f"{shown} does not read: it holds no mapping"
    return None


def _unread(shown: str, exc: Exception) -> str:
    said = (exc.strerror or str(exc)) if isinstance(exc, OSError) else why(exc)
    return f"{shown} does not read: {said}"
