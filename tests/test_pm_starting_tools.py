"""The check of fixers counts each tool an adapter says starts an agent (#4271; ADR-124
point 4, Implications, Task 6).

- a tool the Claude Code adapter's declaration names as starting an agent makes an agent
  that holds it no fixer;
- the check's own list, `Agent` and `Task`, stands whatever the declaration names;
- where the reader of tool access, the name it is asked by or the declaration cannot be
  read, that list alone stands.

Each test runs the check that every fixer command calls, over a tree that holds the
agents area's own reader and a declaration written here.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"))

from _lib import fixers  # noqa: E402

READER = Path(".pkit") / "agents" / "tool_access.py"
DECLARATION = Path(".pkit") / "adapters" / "claude-code" / "tool-access.json"
FIXER = "page-fixer"

#: A tool no list of the check's own names, which a later harness might gain.
LATER_TOOL = "Delegate"


def _declaration(*starting: str, **change: Any) -> str:
    """A version-2 declaration that names *starting* as the tools that start an agent."""
    names = {"pattern": "[A-Z][A-Za-z]*", "argument": True, "description": "a tool's name"}
    document = {
        "schema_version": 2,
        "harness": "A harness",
        "keys": {"tools": "tools", "withheld": "disallowedTools"},
        "name_forms": [names],
        "known_tools": ["Agent", LATER_TOOL, "Read", "Task", "Write"],
        "withheld_admits": [],
        "agent_starting_tools": [
            {
                "tool": tool,
                "one_name_narrows": False,
                "several_names_narrow": False,
                "several_names_separators": [],
            }
            for tool in starting
        ],
    }
    return json.dumps({**document, **change})


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """A tree with the agents area's reader, whose adapter names `LATER_TOOL`."""
    (tmp_path / READER).parent.mkdir(parents=True)
    shutil.copyfile(REPO_ROOT / READER, tmp_path / READER)
    _write(tmp_path / DECLARATION, _declaration(LATER_TOOL))
    return tmp_path


def _problems(root: Path, tool: str) -> list[str]:
    """What the check says of the project's fixer where its agent is granted *tool*."""
    _write(
        root / ".claude" / "agents" / f"{FIXER}.md",
        f"---\nname: {FIXER}\ntools: [Read, Write, '{tool}']\n---\n\nBody.\n",
    )
    entry = fixers.Entry("handbook", FIXER, "your handbook", fixers.PROJECT_FILLER)
    (checked,) = fixers.check(fixers.Point(True, entries=(entry,)), root, dict)
    return [problem.text for problem in checked.problems]


def _starts_agents(tool: str) -> list[str]:
    return [f"agent {FIXER} holds {tool}, a tool that starts agents, and a fixer only proposes"]


@pytest.mark.parametrize("granted", [LATER_TOOL, f"{LATER_TOOL}(worker)"])
def test_an_agent_that_holds_a_declared_starting_tool_is_no_fixer(tree: Path, granted: str) -> None:
    assert _problems(tree, granted) == _starts_agents(LATER_TOOL)
    assert not list(tree.rglob("__pycache__"))


def test_a_tool_the_declaration_only_knows_makes_no_agent_unfit(tree: Path) -> None:
    _write(tree / DECLARATION, _declaration("Agent"))
    assert _problems(tree, LATER_TOOL) == []


@pytest.mark.parametrize("starting", [(), (LATER_TOOL,)], ids=["names-none", "names-another"])
@pytest.mark.parametrize("tool", ["Agent", "Task"])
def test_the_check_s_own_list_stands_whatever_the_declaration_names(
    tree: Path, starting: tuple[str, ...], tool: str
) -> None:
    _write(tree / DECLARATION, _declaration(*starting))
    assert _problems(tree, tool) == _starts_agents(tool)


@pytest.mark.parametrize(
    ("path", "text"),
    [
        (READER, None),
        (READER, "def broken(:\n"),
        (READER, "def read_declaration(adapter_folder):\n    return None\n"),
        (DECLARATION, None),
        (DECLARATION, "{"),
        (DECLARATION, _declaration(LATER_TOOL, schema_version=3)),
    ],
    ids=[
        "no-reader",
        "a-reader-that-does-not-load",
        "a-reader-without-the-new-names",
        "no-declaration",
        "a-declaration-that-is-not-json",
        "a-declaration-of-an-unknown-version",
    ],
)
def test_the_check_s_own_list_alone_stands_where_the_declaration_cannot_be_read(
    tree: Path, path: Path, text: str | None
) -> None:
    if text is None:
        (tree / path).unlink()
    else:
        _write(tree / path, text)
    assert _problems(tree, "Agent") == _starts_agents("Agent")
    assert _problems(tree, "Task") == _starts_agents("Task")
    assert _problems(tree, LATER_TOOL) == []
