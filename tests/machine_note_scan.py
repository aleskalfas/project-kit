"""Finds each hidden pkit literal that code, an agent's definition or a prompt
holds ([pkit:ADR-119] point 6), for the guards on machine-read notes.

A *literal* is the name that opens a hidden pkit line, a label's mark or a prefix
a reader matches by: `pkit:audit` in ``"<!-- pkit:audit v=1"`` and in
``PREFIX = "pkit:audit"`` alike. One that ends in ``-`` or ``:`` is the start of a
name the code completes or matches the rest of.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CAPABILITIES = REPO_ROOT / ".pkit/capabilities"
PROJECT_MANAGEMENT = CAPABILITIES / "project-management"

_NAME = r"pkit[-:](?:[a-z0-9]+[-:]?)*"
#: The name after a comment's opening, as written or as a pattern spells the space.
_OPENED = re.compile(rf"(?:<!--(?:\s|\\s[*+]?)*/?|\((?=pkit:[a-z-]+=))({_NAME})")
#: A string that is a prefix itself, as a constant a marker is built from.
_PREFIX = re.compile(rf"(?:<!--\s*)?/?({_NAME})(?=$|\s|\\)")


def opened_in(text: str) -> set[str]:
    """Each literal that opens a hidden line or a mark in ``text``."""
    return {_trimmed(found) for found in _OPENED.findall(text)}


def _trimmed(name: str) -> str:
    """``name`` without the colon that sets its fields apart, as in `pkit-hook: `."""
    return name.rstrip(":")


@dataclass(frozen=True)
class Literals:
    """What one file holds: each literal that opens a hidden line or a mark, and each
    string of its own that could be a prefix of one, such as a constant."""

    opened: frozenset[str]
    prefixes: frozenset[str] = frozenset()


def literals(path: Path, source: str | None = None) -> Literals:
    """The literals of ``path``. In Python, what its strings hold, a docstring and a
    comment aside; in any other file, what its text holds."""
    source = path.read_text(encoding="utf-8") if source is None else source
    if path.suffix != ".py":
        return Literals(frozenset(opened_in(source)))
    opened: set[str] = set()
    prefixes: set[str] = set()
    for value in _strings(ast.parse(source)):
        opened |= opened_in(value)
        whole = _PREFIX.match(value)
        if whole:
            prefixes.add(_trimmed(whole.group(1)))
    return Literals(frozenset(opened), frozenset(prefixes - opened))


#: GitHub's endpoint for one account's access to a repository, up to the account.
_PERMISSION = re.compile(r"\bcollaborators/")


def permission_asked(path: Path, source: str | None = None) -> bool:
    """Whether ``path`` names GitHub's endpoint for an account's permission on the
    repository: in Python, in a string of its own, a docstring aside."""
    source = path.read_text(encoding="utf-8") if source is None else source
    held = _strings(ast.parse(source)) if path.suffix == ".py" else [source]
    return any(_PERMISSION.search(text) for text in held)


def _strings(tree: ast.AST) -> Iterator[str]:
    docs = {
        id(node.body[0].value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef)
        and node.body
        and isinstance(node.body[0], ast.Expr)
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            yield node.value


def scanned() -> list[Path]:
    """Every capability's scripts, agent definitions, skills and the schemas that hold
    words a command writes, the prompts a script holds among them."""
    found: set[Path] = set()
    for capability in CAPABILITIES.iterdir():
        found |= set(capability.glob("scripts/**/*.py"))
        found |= set(capability.glob("scripts/**/*.sh"))
        found |= set(capability.glob("agents/*.md"))
        found |= set(capability.glob("agent.md"))
        found |= set(capability.glob("skills/**/*.md"))
    found |= set(PROJECT_MANAGEMENT.glob("schemas/*.yaml"))
    found |= set(PROJECT_MANAGEMENT.glob("templates/**/*.md"))
    return sorted(p for p in found if "__pycache__" not in p.parts and ".venv" not in p.parts)


@dataclass(frozen=True, order=True)
class Composed:
    """One use of a writer in a module: the library's writer, or the function of the
    audit-log facility and the event type it is given, where that is a literal."""

    called: str
    event: str = ""


#: The facility's functions that build an event, its stamp or its comment.
_FACILITY = ("event", "stamp", "build")


def composed(source: str) -> set[Composed]:
    """Each writer of the library, and each builder of the facility, that ``source``
    reaches by its module's name or imports by its own."""
    found: set[Composed] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom) and node.module:
            home = node.module.rsplit(".", 1)[-1]
            names = [alias.name for alias in node.names]
            if home == "writers":
                found |= {Composed(f"writers.{name}") for name in names}
            if home == "audit_log":
                found |= {Composed(f"audit_log.{n}") for n in names if n in _FACILITY}
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name | ast.Attribute):
            owner = node.value.id if isinstance(node.value, ast.Name) else node.value.attr
            if owner == "writers":
                found.add(Composed(f"writers.{node.attr}"))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            owner = node.func.value
            if isinstance(owner, ast.Name) and owner.id == "audit_log":
                if node.func.attr in _FACILITY:
                    first = node.args[0] if node.args else None
                    event = str(first.value) if isinstance(first, ast.Constant) else ""
                    found.add(Composed(f"audit_log.{node.func.attr}", event))
    return found
