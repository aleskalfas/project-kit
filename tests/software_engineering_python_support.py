"""What the tests of software-engineering-python's bundle on lock files share."""

from __future__ import annotations

from pathlib import Path

from tests.in_process import load


def stale(tree: Path, files: dict[str, str]) -> dict[str, str]:
    """Each lock of the tree that does not fit, with why, `files` written to it first."""
    dependencies, tools = load("software-engineering-python", "dependencies", "tools")
    for name, text in files.items():
        (tree / name).parent.mkdir(parents=True, exist_ok=True)
        (tree / name).write_text(text, encoding="utf-8")
    data = {"tree": str(tree), "checkouts": [], "environment": None}
    found = dependencies.answer(data, tools.located(data, tree))["dependencies"]
    return {entry["file"]: entry["why"] for entry in found["stale"]}
