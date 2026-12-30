"""What an agent of product-development's may do: the tools its definition grants it, read through
the agents area's reader, `.pkit/agents/tool_access.py`, as the deploy and the runner read it; and
what the permission hook answers a shell command of its, through the decision core the hook and the
CLI share, `.pkit/permissions/decide.py`, with the project's model and catalog as `load_model` and
`load_catalog` compose them."""

from __future__ import annotations

import functools
import importlib.util
from collections.abc import Iterable
from pathlib import Path
from types import ModuleType
from typing import Any

REPO = Path(__file__).resolve().parents[1]
CLAUDE_CODE = REPO / ".pkit" / "adapters" / "claude-code"
CAPABILITY = REPO / ".pkit" / "capabilities" / "product-development"


@functools.cache
def _script(rel: str) -> ModuleType:
    """The script at `rel` in `.pkit/`, which is in no package to import it from."""
    path = REPO / ".pkit" / rel
    spec = importlib.util.spec_from_file_location(f"product_development_agents_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- its tools ------------------------------------------------------------------------------


def definition(agent: str) -> str:
    return (CAPABILITY / "agents" / f"{agent}.md").read_text(encoding="utf-8")


@functools.cache
def _access(agent: str) -> Any:
    return _script("agents/tool_access.py").tool_access(definition(agent))


def granted_whole(agent: str) -> set[str]:
    """The tools `agent` is granted, each whole. Fails where it is granted none by name, as by a
    list of those withheld, which gives every tool it leaves out, or one with an argument."""
    access = _access(agent)
    assert access.form == _script("agents/tool_access.py").GRANT
    assert all(entry.argument is None for entry in access.entries)
    return {entry.tool for entry in access.entries}


def lacks(agent: str, tool: str) -> bool:
    return _script("agents/tool_access.py").lacks(_access(agent), tool)


def known_tools() -> frozenset[str]:
    """The tools Claude Code's adapter knows, by that harness's names."""
    declaration = _script("agents/tool_access.py").adapter_declaration(CLAUDE_CODE)
    assert declaration is not None
    return frozenset(declaration.known_tools)


# --- its shell ------------------------------------------------------------------------------


@functools.cache
def _catalog() -> dict[str, Any]:
    return _script("permissions/decide.py").load_catalog(str(REPO))


@functools.cache
def _model() -> dict[str, Any]:
    return _script("permissions/decide.py").load_model(str(REPO), _catalog())


def defined_privileges() -> Iterable[str]:
    return _catalog()["privileges"]


def grants_of(agent: str) -> list[dict[str, Any]]:
    """The grants the capability's fragment gives `agent`."""
    fragment = _script("permissions/decide.py").load_yaml(
        str(CAPABILITY / "permissions" / "grants.yaml")
    )
    return [each for each in fragment["grants"] if each["subject"] == f"agent:{agent}"]


def answered(agent: str, command: str) -> tuple[str, str]:
    """What the hook answers `agent` for the shell command `command`, and why."""
    request = {
        "type": "bash",
        "command": command,
        "cwd": str(REPO),
        "subject": f"agent:{agent}",
    }
    return _script("permissions/decide.py").decide(_model(), _catalog(), request)
