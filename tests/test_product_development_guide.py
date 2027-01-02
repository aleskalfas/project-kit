"""The product guide's definition ([product-development:DEC-004-product-guide],
[product-development:DEC-011-pages-sent]).

**Its tool access (point 6).** The guide is granted its tools, so a tool its grant does not
name is not given, one a later harness release adds among them (COR-013 point 7). Its
definition is read through the agents area's reader, `.pkit/agents/tool_access.py`, as the
deploy and the runner read it, and held to the grant DEC-004 decides:

- its tool access is a grant, never a withheld list, which would give every tool it
  leaves out;
- the grant is the tool that reads a file, the shell, the tool that loads a skill, the
  tools that search files and the tool that sends a file into the person's conversation
  (DEC-011), each whole, with no argument, and the tool that starts an agent for the
  product researcher and the sketcher the project chose, alone (points 6 and 10);
- it lacks every tool that edits a file, the web tools and any connected server's tools;
- it lacks every other tool Claude Code's adapter knows, so a tool that fits none of
  those kinds is not given either.

**The commands of its shell that start an agent (point 6).** The definition names each of them, the
second look at kept pictures and those that review a sketch of a real thing, and the capability
registers each, so the guide is never left without one its skill has it run. That it runs no other
is the definition's word, and no test holds it.

**The skill's sections it cites (point 1).** The definition cites the skill and never
restates it, naming the sections it follows by their titles, in double quotes. Each
quoted title is held to a heading of one of the skill's files, so a section the skill
renames or removes fails here rather than leaving the guide pointed at nothing.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from ruamel.yaml import YAML

REPO = Path(__file__).resolve().parents[1]
READER = REPO / ".pkit" / "agents" / "tool_access.py"
CLAUDE_CODE = REPO / ".pkit" / "adapters" / "claude-code"
CAPABILITY = REPO / ".pkit" / "capabilities" / "product-development"
GUIDE = CAPABILITY / "agents" / "product-guide.md"
SKILL = CAPABILITY / "skills" / "product-development"

#: The grant DEC-004 point 6 decides, by Claude Code's names, each whole.
GRANTED = frozenset({"Read", "Bash", "Skill", "Glob", "Grep", "SendUserFile"})

#: The tool that starts an agent, and whom DEC-004 points 6 and 10 let it start: the researcher
#: by name, and the sketcher the project chose by its category (COR-079 point 3).
START = "Agent"
RESEARCHER = "product-researcher"
SKETCHER = "product-development.sketcher"

#: The tools the grant withholds, in DEC-004 point 6's words, by Claude Code's names.
WITHHELD = {
    "every tool that edits a file": ("Edit", "MultiEdit", "Write", "NotebookEdit"),
    "the web tools": ("WebFetch", "WebSearch"),
    "the older name of the tool that starts an agent": ("Task",),
}

#: The commands that start an agent and that point 6 lets the guide run on the person's yes: the
#: second look at kept pictures, and the review of a sketch of a real thing (DEC-015), of what is
#: written of one (DEC-017), or of which model is one of which (DEC-021 point 2).
STARTS_AN_AGENT = (
    "research look-again",
    "research read-passages",
    "sketch request judge",
    "sketch judge",
    "place judge",
    "models judge",
)

#: A title the definition quotes, in straight or curly double quotes.
QUOTED = re.compile(r"[\"“]([^\"“”]+)[\"”]")

#: A Markdown heading, its title captured.
HEADING = re.compile(r"#{1,6}\s+(.+?)\s*")

FENCE = "```"


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _body(path: Path) -> str:
    """The text of `path` below its front matter."""
    text = path.read_text(encoding="utf-8")
    if text.startswith("---\n"):
        _, _, text = text[len("---\n") :].partition("\n---\n")
    return text


def _headings(path: Path) -> set[str]:
    """The titles of the headings of `path`, outside fenced code."""
    titles: set[str] = set()
    fenced = False
    for line in _body(path).splitlines():
        if line.startswith(FENCE):
            fenced = not fenced
        elif not fenced and (heading := HEADING.fullmatch(line)):
            titles.add(heading.group(1))
    return titles


@pytest.fixture(scope="module")
def reader() -> ModuleType:
    return _load(READER, "tool_access_of_the_product_guide")


@pytest.fixture(scope="module")
def access(reader: ModuleType) -> Any:
    """The guide's tool access, as the reader reads it."""
    return reader.tool_access(GUIDE.read_text(encoding="utf-8"))


def test_the_guide_is_granted_its_tools(reader: ModuleType, access: Any) -> None:
    assert access.form == reader.GRANT


def test_the_grant_is_the_one_its_record_decides(access: Any) -> None:
    whole = {entry.tool for entry in access.entries if entry.argument is None}
    assert whole == GRANTED
    narrowed = [(e.tool, e.argument) for e in access.entries if e.argument is not None]
    assert narrowed == [(START, RESEARCHER), (START, f"<{SKETCHER}>")]


def test_the_guide_starts_the_researcher_and_the_chosen_sketcher_alone(access: Any) -> None:
    """The tool that starts an agent is never granted whole, and what narrows it is an agent
    and an agent category that the capability ships (DEC-004 point 10)."""
    started = [entry.argument for entry in access.entries if entry.tool == START]
    assert None not in started and len(started) == 2
    assert (CAPABILITY / "agents" / f"{RESEARCHER}.md").is_file()
    package = YAML(typ="safe").load((CAPABILITY / "package.yaml").read_text(encoding="utf-8"))
    points = package["connections"]["extension-points"]["accepts"].values()
    assert [each["agent-category"] for each in points if "agent-category" in each] == [SKETCHER]


@pytest.mark.parametrize("tool", [tool for tools in WITHHELD.values() for tool in tools])
def test_the_guide_lacks_each_tool_it_is_withheld(
    reader: ModuleType, access: Any, tool: str
) -> None:
    assert reader.lacks(access, tool)


def test_the_guide_lacks_every_tool_of_a_connected_server(access: Any) -> None:
    assert not [entry for entry in access.entries if entry.tool.startswith("mcp__")]


def test_the_guide_lacks_every_other_tool_the_adapter_knows(
    reader: ModuleType, access: Any
) -> None:
    declaration = reader.adapter_declaration(CLAUDE_CODE)
    assert declaration is not None
    held = sorted(
        tool
        for tool in declaration.known_tools - GRANTED - {START}
        if not reader.lacks(access, tool)
    )
    assert held == []


def test_each_withheld_tool_is_one_the_adapter_knows(reader: ModuleType) -> None:
    """A withheld name the adapter does not know would hold nothing in the test above."""
    declaration = reader.adapter_declaration(CLAUDE_CODE)
    assert declaration is not None
    unknown = sorted(
        tool for tools in WITHHELD.values() for tool in tools if tool not in declaration.known_tools
    )
    assert unknown == []


@pytest.mark.parametrize("command", STARTS_AN_AGENT)
def test_the_definition_names_each_command_of_its_shell_that_starts_an_agent(command: str) -> None:
    assert re.search(rf"`pkit product {command}[ `]", _body(GUIDE))
    package = YAML(typ="safe").load((CAPABILITY / "package.yaml").read_text(encoding="utf-8"))
    entry = package["commands"]
    for word in command.split():
        entry = entry[word]
    assert (CAPABILITY / entry["script"]).is_file()


def test_each_section_the_definition_cites_is_a_heading_of_the_skill() -> None:
    cited = set(QUOTED.findall(_body(GUIDE)))
    assert cited, "the definition quotes no section of the skill"
    headings = set().union(*(_headings(path) for path in SKILL.glob("*.md")))
    assert sorted(cited - headings) == []
