"""A module the core keeps in the project's `.pkit/` tree, where no package installs it, such
as the lifecycle's ownership module or the reader of the agents' overlay. Its own docstring
has a caller load it from its file, so this is the one place the capability does."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType


def load(root: Path, path: Path, name: str) -> ModuleType:
    """The module at `path` in the repository at `root`, loaded as `name` with no bytecode
    written into the tree. Whatever keeps it from loading is raised."""
    spec = importlib.util.spec_from_file_location(name, root / path)
    if spec is None or spec.loader is None:
        raise ImportError("no loader")
    module = importlib.util.module_from_spec(spec)
    writes_none = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = writes_none
    return module
