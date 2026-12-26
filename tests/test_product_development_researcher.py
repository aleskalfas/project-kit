"""The product researcher ([product-development:DEC-003-product-research] point 4): its tool
access, and the permission fragment that holds its shell to its one save.

**Its tool access.** The researcher is granted its tools
(`tests/product_development_agents.py`, as all below):

- the grant is the web tools, the shell and the tool that writes a whole file, each
  whole;
- it lacks every tool that reads or searches a file or edits one in place, any connected
  server's tools and the tool that starts another agent;
- it lacks every other tool Claude Code's adapter knows.

**The deny.** The capability's privilege-catalog fragment defines
`product-development:beyond-research-save`, and its grants fragment denies it to
`agent:product-researcher`:

- the deny binds on every other command, on the save with any other word, and on the
  save with a redirection reading or writing a file;
- it binds on none of the researcher's own saves, for a principle's id, a factor's or an
  exploration's, under either of the capability's names, written as its definition
  writes them;
- it binds on no other subject.
"""

from __future__ import annotations

import pytest

from tests import product_development_agents as agents

RESEARCHER = "product-researcher"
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
#: exploration's, each with its parts joined by two hyphens, under either name the
#: capability answers to (DEC-005 point 4).
SAVES = (
    f"pkit product research add habits-lab--pri-007 --from {FOLDER}/a.yaml",
    f"pkit product research add bike-repair--fa-003 --from {FOLDER}/streaks-2.yaml",
    f"pkit product-development research add habits-lab--pri-1000 --from {FOLDER}/x.yaml",
    f"pkit product research add cafe--fa-012 --from ./{FOLDER}/a.yaml",
    f'pkit product research add habits-lab--pri-007 --from "{FOLDER}/a.yaml"',
    f"pkit product research add bike-repair--ex-002-battery-failures --from {FOLDER}/r.yaml",
    f"pkit product-development research add cafe--ex-1000-cups --from ./{FOLDER}/r-2.yaml",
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
    "pkit product new-exploration bike-repair --slug battery-failures --field x --cover y "
    "--depth overview --purpose z --person-decided",
    "pkit product show bike-repair--ex-002-battery-failures --task",
    "pkit product research add bike-repair--ex-002-battery-failures--01-roadside-repairs "
    f"--from {FOLDER}/r.yaml",
    f"pkit product research add bike-repair--ex-002 --from {FOLDER}/r.yaml",
    f"pkit product research add bike-repair--ex-02-battery-failures --from {FOLDER}/r.yaml",
    f"pkit product research add bike-repair--ex-002-Battery --from {FOLDER}/r.yaml",
    "pkit product research set-aside "
    "bike-repair--ex-002-battery-failures--01-roadside-repairs --person-decided",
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


# --- its tool access ------------------------------------------------------------------------


def test_the_grant_is_the_one_its_record_decides() -> None:
    assert agents.granted_whole(RESEARCHER) == GRANTED


@pytest.mark.parametrize("tool", [tool for tools in WITHHELD.values() for tool in tools])
def test_the_researcher_lacks_each_tool_it_is_withheld(tool: str) -> None:
    assert agents.lacks(RESEARCHER, tool)


def test_the_researcher_lacks_every_other_tool_the_adapter_knows() -> None:
    known = agents.known_tools()
    assert sorted(GRANTED - known) == []
    assert sorted(t for t in known - GRANTED if not agents.lacks(RESEARCHER, t)) == []
    assert sorted(t for tools in WITHHELD.values() for t in tools if t not in known) == []


# --- the deny -------------------------------------------------------------------------------


def test_the_fragment_defines_the_privilege_and_denies_it_to_the_researcher() -> None:
    assert PRIVILEGE in agents.defined_privileges()
    assert agents.grants_of(RESEARCHER) == [
        {
            "subject": "agent:product-researcher",
            "privilege": f"[privilege-catalog:{PRIVILEGE}]",
            "effect": "deny",
        }
    ]


@pytest.mark.parametrize("command", [*OTHERS, *REDIRECTIONS])
def test_the_deny_binds_on_every_other_command_and_redirection(command: str) -> None:
    decision, reason = agents.answered(RESEARCHER, command)
    assert decision == "deny", reason
    assert PRIVILEGE in reason


@pytest.mark.parametrize("command", SAVES)
def test_the_deny_binds_on_none_of_the_researcher_s_saves(command: str) -> None:
    decision, reason = agents.answered(RESEARCHER, command)
    assert decision != "deny", reason


@pytest.mark.parametrize("command", [OTHERS[0], OTHERS[4], REDIRECTIONS[0]])
def test_the_deny_binds_on_no_other_subject(command: str) -> None:
    decision, reason = agents.answered("product-guide", command)
    # An allow's reason lists every privilege the command matches, this one
    # included, so only a deny that names it would show it binding here.
    assert not (decision == "deny" and PRIVILEGE in reason), (decision, reason)
