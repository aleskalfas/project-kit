"""What Claude Code itself recorded of one session, as the probe of starting agents
(`probe-agent-start.py`) reads it from the harness's own folder.

The harness keeps the session's transcript in `projects/<folder>/<session>.jsonl` and, for
each agent it started, a pair of files under `projects/<folder>/<session>/subagents/`: its
transcript, and a `.meta.json` with the type it ran as, the call that started it and the
agent that made the call. A transcript holds each call with its result, and the
instructions and the tools each request to the model carried. So a start is read from the
record the harness made of it, never from what a model said.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _sign_in_probe_stream import read_calls
from _start_probe_plan import TOOLS

#: A request whose tools include one of these may hold more tools than it lists.
DEFERRING_TOOLS = ("ToolSearch", "DeferredToolPlaceholder")


@dataclass(frozen=True)
class Attempt:
    """One call of a tool that starts an agent: its id, the agent it names, if any, its
    result's text, None where it has none, and whether the harness marked it an error."""

    call_id: str
    wanted: str | None
    text: str | None
    is_error: bool


@dataclass(frozen=True)
class Agent:
    """One agent of the session, the session's own included: the type it ran as, '' where
    the record names none, the call that started it, the id of the agent that made that
    call, the instructions and tools its requests carried, and the starts it tried."""

    ran_as: str
    agent_id: str
    started_by: str
    parent_id: str
    instructions: str
    tools: frozenset[str]
    attempts: tuple[Attempt, ...]

    @property
    def can_start(self) -> bool | None:
        """Whether it held a tool that starts an agent; None where the record cannot say."""
        if self.tools & set(TOOLS):
            return True
        if not self.tools or self.tools & set(DEFERRING_TOOLS):
            return None
        return False


@dataclass(frozen=True)
class Record:
    """One session: its own agent, every agent started in it, and the harness's versions
    its transcript names."""

    session: Agent
    started: tuple[Agent, ...]
    versions: frozenset[str] = frozenset()

    @property
    def _callers(self) -> dict[str, str]:
        """The id of the agent that made each recorded call, by the call's id."""
        return {
            attempt.call_id: one.agent_id
            for one in (self.session, *self.started)
            for attempt in one.attempts
        }

    def tied(self, started: Agent) -> bool:
        """Whether a transcript holds the call that started the agent."""
        return started.started_by in self._callers

    def started_from(self, agent: Agent) -> tuple[Agent, ...]:
        """The agents `agent` started: those whose starting call it made or, where no
        transcript holds that call, those recorded as its own."""
        caller = self._callers
        return tuple(
            one
            for one in self.started
            if caller.get(one.started_by, one.parent_id) == agent.agent_id
        )

    def all_of(self, name: str) -> tuple[Agent, ...]:
        """Each agent started in the session that ran as `name`."""
        return tuple(one for one in self.started if one.ran_as == name)


def _entries(lines: list[bytes]) -> list[dict[str, Any]]:
    entries = []
    for line in lines:
        try:
            entry = json.loads(line.decode("utf-8", errors="replace"))
        except ValueError:
            continue
        if isinstance(entry, dict):
            entries.append(entry)
    return entries


def _requests(entries: list[dict[str, Any]]) -> tuple[str, frozenset[str]]:
    """The instructions, and the names of the tools, the requests carried."""
    texts: list[str] = []
    tools: set[str] = set()
    for entry in entries:
        shape = entry.get("shape")
        if entry.get("type") != "api-request-shape" or not isinstance(shape, dict):
            continue
        system = shape.get("system")
        if isinstance(system, str):
            texts.append(system)
        for block in system if isinstance(system, list) else []:
            if isinstance(block, dict):
                texts.append(str(block.get("text", "")))
        listed = shape.get("tools")
        for tool in listed if isinstance(listed, list) else []:
            if isinstance(tool, dict) and isinstance(tool.get("name"), str):
                tools.add(tool["name"])
    return "\n".join(texts), frozenset(tools)


def _attempts(lines: list[bytes]) -> tuple[Attempt, ...]:
    calls, _refused = read_calls(lines)
    found = []
    for call_id, call in calls.items():
        if call.tool in TOOLS:
            wanted = call.input.get("subagent_type")
            found.append(
                Attempt(
                    call_id,
                    wanted if isinstance(wanted, str) and wanted else None,
                    call.text,
                    call.is_error,
                )
            )
    return tuple(found)


def _agent(path: Path, ran_as: str, agent_id: str, started_by: str, parent_id: str) -> Agent:
    try:
        lines = path.read_bytes().splitlines()
    except FileNotFoundError:
        lines = []
    instructions, tools = _requests(_entries(lines))
    return Agent(ran_as, agent_id, started_by, parent_id, instructions, tools, _attempts(lines))


def _versions(entries: list[dict[str, Any]]) -> frozenset[str]:
    """The harness's versions that wrote the transcript, as its entries name them."""
    named = (entry.get("version") for entry in entries)
    return frozenset(version for version in named if isinstance(version, str) and version)


def _session_type(entries: list[dict[str, Any]]) -> str:
    """The agent the harness recorded the session as running, or ''."""
    for entry in entries:
        if entry.get("type") == "agent-setting" and isinstance(entry.get("agentSetting"), str):
            return entry["agentSetting"]
    return ""


def read(config: Path, session_id: str) -> Record | None:
    """The harness's record of the session, under its folder `config`; None where it holds
    none."""
    transcript = next(iter(config.glob(f"projects/*/{session_id}.jsonl")), None)
    if transcript is None:
        return None
    started = []
    for path in sorted((transcript.parent / session_id).glob("subagents/**/*.meta.json")):
        meta = next(iter(_entries([path.read_bytes()])), {})
        stem = path.name[: -len(".meta.json")]
        started.append(
            _agent(
                path.with_name(f"{stem}.jsonl"),
                str(meta.get("agentType", "")),
                stem[len("agent-") :] if stem.startswith("agent-") else stem,
                str(meta.get("toolUseId", "")),
                str(meta.get("parentAgentId", "")),
            )
        )
    entries = _entries(transcript.read_bytes().splitlines())
    session = _agent(transcript, _session_type(entries), "", "", "")
    return Record(session, tuple(started), _versions(entries))
