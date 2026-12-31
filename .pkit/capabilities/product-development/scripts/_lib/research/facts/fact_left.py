"""Where what a reading leaves for its next call lies (DEC-015 points 3 and 8): a folder for each
product in the agent workspace, and the lock its files are changed under, since two calls may run at
once. It lies apart from what the runs came to, which each call takes in and removes."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from _lib.common import locking

WORKSPACE = ".agent-workspace/product-development/readings-left"


def folder(root: Path, product: str) -> Path:
    return root / WORKSPACE / product


@contextmanager
def locked(root: Path, product: str) -> Iterator[None]:
    """Hold the lock of what the readings of `product` leave, for as long as the block runs, which
    is never while an agent reads."""
    held = folder(root, product)
    held.mkdir(parents=True, exist_ok=True)
    with locking.folder_locked(held):
        yield
