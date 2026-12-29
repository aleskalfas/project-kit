"""The tools that an adapter's declaration names as starting an agent (ADR-124 point 4).

The adapter that deploys agents (`_lib/agents`) declares its harness's tools as data. The
one reader of that declaration is the agents area's reader of tool access, which its own
docstring has a caller load from its file, since no package installs it.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

from _lib import agents as agent_files

#: The agents area's reader of tool access, under the repo root.
READER_PATH = (".pkit", "agents", "tool_access.py")


def declared(repo_root: Path) -> frozenset[str]:
    """The tools that start an agent, as the adapter in the tree at `repo_root` declares
    them. Empty where it names none, and where the reader, the name this asks it by or
    the declaration cannot be read. So a caller keeps a list of its own as a floor and
    adds these to it, never the other way round."""
    try:
        reader = _load(repo_root.joinpath(*READER_PATH))
        declaration = reader.adapter_declaration(repo_root.joinpath(*agent_files.ADAPTER_SUBDIR))
        if declaration is None:
            return frozenset()
        return frozenset(tool.tool for tool in declaration.starting_tools)
    except Exception:  # The tree's reader may be of any version, so it may fail in any way.
        return frozenset()


def _load(path: Path) -> ModuleType:
    """The module at `path`, loaded with no bytecode written into the tree."""
    spec = importlib.util.spec_from_file_location("pkit_agents_tool_access", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"{path} is no module")
    module = importlib.util.module_from_spec(spec)
    writes_none = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = writes_none
    return module
