"""Version 2 of an adapter's declaration of tool access: the tools that start an agent, and
how far the harness was measured to narrow them (ADR-124 point 4).

- the reader reads both versions under its new names, and refuses a version-2 declaration
  that says something it does not know or could not hold, as its schema does;
- a grant that names agents stands only where the harness was measured to narrow the tool
  to as many as it names, in a form it was measured to hold;
- an entry whose whole argument is a category's placeholder is left to the check of
  COR-079 point 4;
- the names from before version 2 answer version 1 as they did, and refuse version 2.
"""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import jsonschema
import pytest

REPO = Path(__file__).resolve().parents[1]
CLAUDE_CODE = REPO / ".pkit" / "adapters" / "claude-code"
SCHEMA = REPO / ".pkit" / "schemas" / "tool-access.schema.json"


def _load() -> Any:
    path = REPO / ".pkit" / "agents" / "tool_access.py"
    spec = importlib.util.spec_from_file_location("starting_tools_reader", path)
    assert spec is not None and spec.loader is not None
    module: ModuleType = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reader = _load()


def _tool(**change: Any) -> dict[str, Any]:
    """`Agent`, measured to be narrowed to one name and to several."""
    return {
        "tool": "Agent",
        "one_name_narrows": True,
        "several_names_narrow": True,
        "several_names_separators": [", ", ","],
        **change,
    }


ONE_ONLY = _tool(several_names_narrow=False, several_names_separators=[])
NOT_AT_ALL = _tool(one_name_narrows=False, several_names_narrow=False, several_names_separators=[])


def _version_1() -> dict[str, Any]:
    document = json.loads((CLAUDE_CODE / "tool-access.json").read_text(encoding="utf-8"))
    document.pop("agent_starting_tools", None)
    return {**document, "schema_version": 1}


def _version_2(*tools: Any, **change: Any) -> dict[str, Any]:
    document = {**copy.deepcopy(_version_1()), "schema_version": 2}
    return {**document, "agent_starting_tools": list(tools), **change}


def _folder(root: Path, document: object) -> Path:
    folder = root / "adapter"
    folder.mkdir(exist_ok=True)
    (folder / "tool-access.json").write_text(json.dumps(document), encoding="utf-8")
    return folder


def _refusal(
    root: Path, document: object, tools: str, placeholders: frozenset[Any] = frozenset()
) -> str | None:
    declaration = reader.adapter_declaration(_folder(root, document))
    access = reader.tool_access(f"---\nname: a\ntools: [{tools}]\n---\n")
    return reader.access_refusal(access, ["name", "tools"], declaration, placeholders)


# --- both versions, under the new names ------------------------------------------------------


def test_the_reader_reads_both_versions(tmp_path: Path) -> None:
    first = reader.adapter_declaration(_folder(tmp_path, _version_1()))
    assert (first.version, first.starting_tools) == (1, ())
    second = reader.adapter_declaration(_folder(tmp_path, _version_2(_tool())))
    assert second.version == 2
    agent = second.starting_tool("Agent")
    assert (agent.one, agent.several, agent.separators) == (True, True, (", ", ","))
    assert second.starting_tool("Task") is None
    assert reader.adapter_declaration(_folder(tmp_path, _version_2())).starting_tools == ()
    assert reader.adapter_declaration(tmp_path) is None


@pytest.mark.parametrize(
    ("document", "cause", "in_schema"),
    [
        ({**_version_1(), "schema_version": 3}, "this reader reads versions 1 and 2", True),
        ({**_version_1(), "schema_version": 2}, "it lacks agent_starting_tools", True),
        ({**_version_1(), "agent_starting_tools": []}, "does not know: agent_starting_tools", True),
        (_version_2(agent_starting_tools={}), "`agent_starting_tools` is not a list", True),
        (_version_2("Agent"), "which is not an object", True),
        (_version_2(_tool(measured="yes")), "keys the reader does not know: measured", True),
        (_version_2({"tool": "Agent"}), "a tool that lacks one_name_narrows", True),
        (_version_2(_tool(tool=1)), "which is not a tool's name", True),
        (_version_2(_tool(one_name_narrows="yes")), "other than true or false", True),
        (_version_2(_tool(several_names_separators=[])), "an empty one where they do not", True),
        (_version_2(_tool(several_names_narrow=False)), "an empty one where they do not", True),
        (_version_2(_tool(several_names_separators=["-"])), "part of one agent's name", True),
        (_version_2(_tool(), _tool()), "names Agent twice", False),
        (_version_2(_tool(tool="Helper")), "not among its `known_tools`", False),
        (_version_2(_tool(), name_forms=[]), "takes no form in its `name_forms`", False),
    ],
)
def test_a_declaration_that_says_what_it_may_not_is_refused(
    tmp_path: Path, document: dict[str, Any], cause: str, in_schema: bool
) -> None:
    with pytest.raises(reader.BadDeclaration) as refused:
        reader.adapter_declaration(_folder(tmp_path, document))
    assert cause in str(refused.value)
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert bool(list(jsonschema.Draft202012Validator(schema).iter_errors(document))) is in_schema


@pytest.mark.parametrize(
    "document", [_version_1(), _version_2(), _version_2(_tool(), {**ONE_ONLY, "tool": "Task"})]
)
def test_the_schema_admits_what_the_reader_reads(tmp_path: Path, document: Any) -> None:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    assert list(jsonschema.Draft202012Validator(schema).iter_errors(document)) == []
    assert reader.adapter_declaration(_folder(tmp_path, document)) is not None


# --- a grant that names agents ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("measured", "tools", "says"),
    [
        (_tool(), "Agent(worker)", None),
        (_tool(), "'Agent(worker, reviewer)'", None),
        (_tool(), "'Agent(worker,reviewer)'", None),
        (_tool(), "Agent", None),
        (_tool(), "'Agent(worker | reviewer)'", "only in the form `Agent(a, b)` or `Agent(a,b)`"),
        (_tool(), "'Agent(worker, reviewer,third)'", "only in the form"),
        (_tool(), "'Agent(*)'", "only in the form"),
        (ONE_ONLY, "Agent(worker)", None),
        (ONE_ONLY, "'Agent(worker, reviewer)'", "not to narrow `Agent` to several agents"),
        (NOT_AT_ALL, "Agent(worker)", "not to narrow `Agent` to the one agent it names"),
        (NOT_AT_ALL, "'Agent(worker, reviewer)'", "so it could start any: take the entry out"),
        (NOT_AT_ALL, "Agent", None),
        (NOT_AT_ALL, "Task(worker)", None),
        # A placeholder that is part of an argument reads as a name (COR-075 point 8).
        (_tool(), "'Agent(<product.sketcher>, worker)'", None),
        (NOT_AT_ALL, "'Agent(<product.sketcher>, worker)'", "to several agents"),
    ],
)
def test_a_grant_that_names_agents_stands_only_as_far_as_was_measured(
    tmp_path: Path, measured: dict[str, Any], tools: str, says: str | None
) -> None:
    refusal = _refusal(tmp_path, _version_2(measured), tools)
    if says is None:
        assert refusal is None
    else:
        assert refusal is not None and says in refusal


def test_under_version_1_every_grant_that_names_agents_stands(tmp_path: Path) -> None:
    assert _refusal(tmp_path, _version_1(), "Agent(worker), 'Task(a, b)'") is None


def test_a_placeholder_entry_is_left_to_the_check(tmp_path: Path) -> None:
    category = "Agent(<product.sketcher>)"
    left = frozenset({reader.Entry("Agent", "<product.sketcher>")})
    document = _version_2(NOT_AT_ALL)
    assert _refusal(tmp_path, document, category, left) is None
    assert _refusal(tmp_path, document, category) is not None
    assert _refusal(tmp_path, document, f"{category}, Agent(worker)", left) is not None


# --- the names from before version 2 --------------------------------------------------------------


@pytest.mark.parametrize(
    "front",
    [
        "tools: [Read, Agent(worker)]\n",
        "tools: ['Task(a, b)']\n",
        "tools: [read-file]\n",
        "withheld: [Workflow]\n",
        "withheld: [Wrokflow]\n",
        "withheld: ['Bash(rm:*)']\n",
        "",
    ],
)
def test_the_old_names_answer_version_1_as_the_new_ones_do(tmp_path: Path, front: str) -> None:
    folder = _folder(tmp_path, _version_1())
    declaration = reader.read_declaration(folder)
    # A pattern compiled twice from one text is one object, so the two answers compare.
    assert declaration == reader.adapter_declaration(folder)
    access = reader.tool_access(f"---\nname: a\n{front}---\n")
    old = reader.harness_refusal(access, ["name"], declaration)
    assert old == reader.access_refusal(access, ["name"], declaration, frozenset())


def test_the_old_names_refuse_version_2_and_name_what_reads_it(tmp_path: Path) -> None:
    folder = _folder(tmp_path, _version_2(_tool()))
    with pytest.raises(reader.BadDeclaration) as refused:
        reader.read_declaration(folder)
    said = str(refused.value)
    assert said.startswith("its schema version is 2, and this reader reads version 1 only")
    assert "`adapter_declaration` reads it" in said
    access = reader.tool_access("---\nname: a\n---\n")
    judged = reader.harness_refusal(access, ["name"], reader.adapter_declaration(folder))
    assert judged is not None and said in judged
