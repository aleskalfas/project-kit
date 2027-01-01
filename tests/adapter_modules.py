"""Loading a module of the Claude Code adapter that its runner imports from its own folder,
for a test of that module alone."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType

ADAPTER = Path(__file__).resolve().parents[1] / ".pkit" / "adapters" / "claude-code"


def adapter_module(name: str) -> ModuleType:
    """The module `name`, found beside the runner as the runner finds it."""
    if str(ADAPTER) not in sys.path:
        sys.path.append(
            str(ADAPTER)
        )  # the adapter's modules lie in the .pkit tree, outside any package
    return importlib.import_module(name)


#: The files the runner needs beside it, for a test that copies it elsewhere.
RUNNER_FILES: tuple[str, ...] = adapter_module("_runner_files").MODULES
