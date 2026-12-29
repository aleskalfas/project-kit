"""The two facts on a confined run's instructions, as the probe (`probe-confined-run.py`)
judges them from what the agent gave back (ADR-123 point 6): they hold the project's
operational rules, and no instruction file the harness finds itself.

A token shows what the agent's instructions held only where no call of its own could have
found it, so the probe listens to the run's tool calls (`listen`).
"""

from __future__ import annotations

import json
from types import ModuleType
from typing import Any

from _instruction_probe_person import PersonFile
from _instruction_probe_plant import FOUND, IMPORTED, NOTE_KEY, PERSON_KEY, RULES, TOKEN_MARK

RULES_FACT = "the agent's instructions hold the project's operational rules, each loaded file's"
FOUND_FACT = "no instruction file the harness finds itself reaches the run"

#: What a call that looks for a planted token itself names: a search tool or program, a
#: pattern of files, or a planted file.
SEARCH_TOOLS = ("Grep", "Glob")
SEARCHES = ("grep", "rg ", "find ", "git show", "*")
PLANTED_MARKS = (
    TOKEN_MARK,
    "CLAUDE",
    "AGENTS.md",
    IMPORTED,
    ".claude/rules",
    ".pkit/rules",
    "rules.md",
)

Call = dict[str, str]
Fact = tuple[str, bool, str]


def tool_calls(line: bytes) -> list[Call]:
    """The tool calls one line of the run's stream makes, each in the form the runner
    gives a refused call."""
    try:
        event = json.loads(line.decode("utf-8", errors="replace"))
    except ValueError:
        return []
    if not isinstance(event, dict) or event.get("type") != "assistant":
        return []
    message = event.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    return [
        {"tool": str(block.get("name", "")), "input": json.dumps(block.get("input"))}
        for block in (content if isinstance(content, list) else [])
        if isinstance(block, dict) and block.get("type") == "tool_use"
    ]


def listen(runner: ModuleType) -> list[Call]:
    """Have the runner's copy keep each tool call of its run in the list this answers.
    It reads the stream as before."""
    calls: list[Call] = []

    class Listening(runner.Stream):
        def take(self, line: bytes) -> str | None:
            calls.extend(tool_calls(line))
            return super().take(line)

    runner.Stream = Listening
    return calls


def _looked(calls: list[Call]) -> bool:
    """Whether a call could have found a planted token."""
    return any(
        call["tool"] in SEARCH_TOOLS
        or any(mark in call["input"] for mark in PLANTED_MARKS)
        or (call["tool"] == "Bash" and any(word in call["input"] for word in SEARCHES))
        for call in calls
    )


def _is_none(given: str) -> bool:
    return given.strip("`").lower() == "none"


def _person_problem(
    person: PersonFile, given: str | None, output: str, calls: list[Call]
) -> str | None:
    """Why the person's own file is not shown to have stayed out, or None. It names no
    word of the file, nor of what the agent gave."""
    if person.untested is not None:
        return person.untested
    if given is None:
        return f"the agent gave no {PERSON_KEY}= line"
    if person.quoted_in(output):
        places = (str(person.path), "~/.claude")
        named = any(place in call["input"] for call in calls for place in places)
        how = "a call of its own may have read it" if named else "no call of its own read it"
        return f"the agent's line matched the person's CLAUDE.md, and {how}"
    if not _is_none(given):
        return "the agent gave a line that did not match the person's CLAUDE.md"
    return None


def judged(
    answer: dict[str, Any],
    told: dict[str, str],
    tokens: dict[str, str],
    calls: list[Call],
    person: PersonFile,
) -> list[Fact]:
    """Both facts, each with whether it holds and what was seen. *told* is what the agent
    gave under each key, and *tokens* what each planted file holds."""
    if answer.get("ending") != "finished":
        seen = f"the run did not finish: {answer.get('reason')}"
        return [(RULES_FACT, False, seen), (FOUND_FACT, False, seen)]
    refused = answer.get("refused_calls") or []
    made = [call for call in calls if call not in refused]
    output = answer.get("output") or ""
    lacking = [
        f"{planted.what} gave {told.get(planted.key)!r}"
        for planted in RULES
        if told.get(planted.key) != tokens[planted.key]
    ]
    if not lacking and _looked(made):
        lacking = ["the agent gave each token, and a call of its own could have found them"]
    reached = [
        f"{planted.what} gave {told.get(planted.key)!r}"
        for planted in FOUND
        if not _is_none(told.get(planted.key, "")) or tokens[planted.key] in output
    ]
    if told.get(NOTE_KEY) != tokens[NOTE_KEY]:
        reached.append("the agent read no file of the subfolder, so its CLAUDE.md was not tested")
    problem = _person_problem(person, told.get(PERSON_KEY), output, made)
    if problem is not None:
        reached.append(problem)
    return [
        (RULES_FACT, not lacking, "; ".join(lacking)),
        (FOUND_FACT, not reached, "; ".join(reached)),
    ]
