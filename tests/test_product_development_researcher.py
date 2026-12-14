"""The product researcher ([product-development:DEC-003-product-research] point 4): its tool
access, and the permission fragment that holds its shell to its one save.

**Its tool access.** The researcher is granted its tools, read through the agents area's
reader, `.pkit/agents/tool_access.py`, as the deploy and the runner read it:

- the grant is the web tools, the shell and the tool that writes a whole file, each
  whole;
- it lacks every tool that reads or searches a file or edits one in place, any connected
  server's tools and the tool that starts another agent;
- it lacks every other tool Claude Code's adapter knows.

**The deny.** The capability's privilege-catalog fragment defines
`product-development:beyond-research-save`, and its grants fragment denies it to
`agent:product-researcher`. Through the decision core the hook and the CLI share, with the
project's model and catalog as `load_model` and `load_catalog` compose them:

- the deny binds on every other command, on the save with any other word, and on the
  save with a redirection reading or writing a file;
- it binds on none of the researcher's own saves, for a principle's id, a factor's or a
  research assignment's, under either of the capability's names, written as its definition
  writes them;
- it binds on no other subject.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[1]
READER = REPO / ".pkit" / "agents" / "tool_access.py"
DECIDE = REPO / ".pkit" / "permissions" / "decide.py"
CLAUDE_CODE = REPO / ".pkit" / "adapters" / "claude-code"
CAPABILITY = REPO / ".pkit" / "capabilities" / "product-development"
RESEARCHER = CAPABILITY / "agents" / "product-researcher.md"
SUBJECT = "agent:product-researcher"
PRIVILEGE = "product-development:beyond-research-save"
FOLDER = ".agent-workspace/product-development/research"

#: The grant DEC-003 point 4 decides, by Claude Code's names.
GRANTED = frozenset({"WebFetch", "WebSearch", "Bash", "Write"})

#: The tools the grant withholds, in DEC-003 point 4's words, by Claude Code's names.
WITHHELD = {
    "every tool that reads or searches a file": ("Read", "Glob", "Grep", "LSP"),
    "every tool that edits a file in place": ("Edit", "MultiEdit", "NotebookEdit"),
    "the tool that starts another agent": ("Agent", "Task"),
}

#: The researcher's saves, as its definition writes them: a principle's id, a factor's and a
#: research assignment's, each with its parts joined by two hyphens, under either name the
#: capability answers to (DEC-005 point 4).
SAVES = (
    f"pkit product research add habits-lab--pri-007 --from {FOLDER}/a.yaml",
    f"pkit product research add bike-repair--fa-003 --from {FOLDER}/streaks-2.yaml",
    f"pkit product-development research add habits-lab--pri-1000 --from {FOLDER}/x.yaml",
    f"pkit product research add cafe--fa-012 --from ./{FOLDER}/a.yaml",
    f'pkit product research add habits-lab--pri-007 --from "{FOLDER}/a.yaml"',
    f"pkit product research add bike-repair--ra-002-battery-failures --from {FOLDER}/r.yaml",
    f"pkit product-development research add cafe--ra-1000-cups --from ./{FOLDER}/r-2.yaml",
    f"pkit product research add habits-lab--pri-007 --from {FOLDER}/a.yaml 2>&1",
)

SAVE = SAVES[0]

#: Every other command, and the save with another word.
OTHERS = (
    "ls",
    "cat .pkit/capabilities/product-development/project/config.yaml",
    "curl https://example.com",
    "git log",
    "pkit product status",
    "pkit product show habits-lab--pri-007",
    "pkit product judge-study habits-lab--pri-007 streak-study applies --person-decided",
    "pkit product research set-aside habits-lab--rn-001 --person-decided",
    "pkit evidence add product-development/principles --records",
    "pkit product research add habits-lab--pri-007 --from /etc/passwd",
    "pkit product research add habits-lab--pri-007 --from "
    "product-development/principles/habits-lab--pri-007.yaml",
    f"pkit product research add habits-lab--pri-007 --from {FOLDER}/../x.yaml",
    f"pkit product research add habits-lab--pri-007 --from {FOLDER}/a.yaml --x",
    f"pkit product research add habits-lab--pri-007 --from={FOLDER}/a.yaml",
    f"pkit product research add habit-app --from {FOLDER}/a.yaml",
    f"pkit product research add habit-app--qu-001 --from {FOLDER}/a.yaml",
    f"pkit product research add habits-lab-pri-007 --from {FOLDER}/a.yaml",
    f"pkit product research add habits-lab--pri-07 --from {FOLDER}/a.yaml",
    f"pkit lean research add meal-plan --from {FOLDER}/a.yaml",
    "pkit product new-assignment bike-repair --slug battery-failures --field x --cover y "
    "--depth overview --purpose z --person-decided",
    "pkit product show bike-repair--ra-002-battery-failures --task",
    "pkit product research add bike-repair--ra-002-battery-failures--01-roadside-repairs "
    f"--from {FOLDER}/r.yaml",
    f"pkit product research add bike-repair--ra-002 --from {FOLDER}/r.yaml",
    f"pkit product research add bike-repair--ra-02-battery-failures --from {FOLDER}/r.yaml",
    f"pkit product research add bike-repair--ra-002-Battery --from {FOLDER}/r.yaml",
    "pkit product research set-aside "
    "bike-repair--ra-002-battery-failures--01-roadside-repairs --person-decided",
    f"/usr/local/bin/pkit product research add habits-lab--pri-007 --from {FOLDER}/a.yaml",
    f"env {SAVE}",
    f"command {SAVE}",
    f"{SAVE} && ls",
    f"ls; {SAVE}",
    f"{SAVE} | tee out.txt",
    f"({SAVE})",
    f"$({SAVE})",
)

#: The save with a redirection reading or writing a file, and a redirection alone.
REDIRECTIONS = (
    f"{SAVE} > out.txt",
    f"{SAVE} >> product-development/principles/habits-lab--pri-007.yaml",
    f"{SAVE} < .pkit/manifest.yaml",
    f"{SAVE} 2> errors.txt",
    "cat < .pkit/manifest.yaml",
    f"echo text > {FOLDER}/a.yaml",
)


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- its tool access ------------------------------------------------------------------------


@pytest.fixture(scope="module")
def reader() -> ModuleType:
    return _load(READER, "tool_access_of_the_product_researcher")


@pytest.fixture(scope="module")
def access(reader: ModuleType) -> Any:
    return reader.tool_access(RESEARCHER.read_text(encoding="utf-8"))


def test_the_researcher_is_granted_its_tools(reader: ModuleType, access: Any) -> None:
    assert access.form == reader.GRANT


def test_the_grant_is_the_one_its_record_decides(access: Any) -> None:
    assert {entry.tool for entry in access.entries} == GRANTED
    assert all(entry.argument is None for entry in access.entries)


@pytest.mark.parametrize("tool", [tool for tools in WITHHELD.values() for tool in tools])
def test_the_researcher_lacks_each_tool_it_is_withheld(
    reader: ModuleType, access: Any, tool: str
) -> None:
    assert reader.lacks(access, tool)


def test_the_researcher_lacks_every_tool_of_a_connected_server(access: Any) -> None:
    assert not [entry for entry in access.entries if entry.tool.startswith("mcp__")]


def test_the_researcher_lacks_every_other_tool_the_adapter_knows(
    reader: ModuleType, access: Any
) -> None:
    declaration = reader.read_declaration(CLAUDE_CODE)
    assert declaration is not None
    known = declaration.known_tools
    assert sorted(GRANTED - known) == []
    assert sorted(t for t in known - GRANTED if not reader.lacks(access, t)) == []
    assert sorted(t for tools in WITHHELD.values() for t in tools if t not in known) == []


# --- the deny -------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def decide_mod() -> ModuleType:
    return _load(DECIDE, "product_development_decide_under_test")


@pytest.fixture(scope="module")
def catalog(decide_mod: ModuleType) -> dict[str, Any]:
    return decide_mod.load_catalog(str(REPO))


@pytest.fixture(scope="module")
def model(decide_mod: ModuleType, catalog: dict[str, Any]) -> dict[str, Any]:
    return decide_mod.load_model(str(REPO), catalog)


def _decided(
    decide_mod: ModuleType,
    model: dict[str, Any],
    catalog: dict[str, Any],
    command: str,
    subject: str = SUBJECT,
) -> tuple[str, str]:
    request = {"type": "bash", "command": command, "cwd": str(REPO), "subject": subject}
    return decide_mod.decide(model, catalog, request)


def test_the_fragment_defines_the_privilege_and_denies_it_to_the_researcher(
    decide_mod: ModuleType, catalog: dict[str, Any]
) -> None:
    assert PRIVILEGE in catalog["privileges"]
    grants = decide_mod.load_yaml(str(CAPABILITY / "permissions" / "grants.yaml"))["grants"]
    assert grants == [
        {
            "subject": SUBJECT,
            "privilege": f"[privilege-catalog:{PRIVILEGE}]",
            "effect": "deny",
        }
    ]


@pytest.mark.parametrize("command", [*OTHERS, *REDIRECTIONS])
def test_the_deny_binds_on_every_other_command_and_redirection(
    decide_mod: ModuleType, model: dict[str, Any], catalog: dict[str, Any], command: str
) -> None:
    decision, reason = _decided(decide_mod, model, catalog, command)
    assert decision == "deny", reason
    assert PRIVILEGE in reason


@pytest.mark.parametrize("command", SAVES)
def test_the_deny_binds_on_none_of_the_researcher_s_saves(
    decide_mod: ModuleType, model: dict[str, Any], catalog: dict[str, Any], command: str
) -> None:
    decision, reason = _decided(decide_mod, model, catalog, command)
    assert decision != "deny", reason


@pytest.mark.parametrize("command", [OTHERS[0], OTHERS[4], REDIRECTIONS[0]])
def test_the_deny_binds_on_no_other_subject(
    decide_mod: ModuleType, model: dict[str, Any], catalog: dict[str, Any], command: str
) -> None:
    decision, reason = _decided(decide_mod, model, catalog, command, "agent:product-guide")
    # An allow's reason lists every privilege the command matches, this one
    # included, so only a deny that names it would show it binding here.
    assert not (decision == "deny" and PRIVILEGE in reason), (decision, reason)
