"""What the runner (`run-agent.py`) reads of the stream the harness reports a run in, as
the run goes: the start report, the result, and what ends the run at once (ADR-066 point 9).

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import json
from typing import Any

#: The one mode such a run starts in: it refuses every call that would ask.
RUN_MODE = "dontAsk"

#: A confined run's tools (ADR-066 point 4): reading, searching, writing new
#: files and the shell.
RUN_TOOLS = ("Read", "Glob", "Grep", "Write", "Bash")


def start_report_mismatch(report: dict[str, Any], tools: tuple[str, ...] = RUN_TOOLS) -> str | None:
    """Where the harness's start report does not match the run's settings
    (ADR-066 point 9): its mode, a tool outside *tools*, the run's, any MCP server
    or plugin. None when it matches."""
    mode = report.get("permissionMode")
    if mode != RUN_MODE:
        return f"the harness started in the mode {mode!r}, not {RUN_MODE}"
    offered = report.get("tools")
    if not isinstance(offered, list):
        return "the start report names no tools"
    extra = sorted(str(tool) for tool in offered if tool not in tools)
    if extra:
        return "the harness offers tools outside the run's: " + ", ".join(extra)
    for key, what in (
        ("mcp_servers", "MCP servers"),
        ("mcp_server_errors", "MCP servers"),
        ("plugins", "plugins"),
        ("plugin_errors", "plugins"),
    ):
        listed = report.get(key, [] if key.endswith("errors") else None)
        if not isinstance(listed, list):
            return f"the start report does not list the harness's {what}"
        if listed:
            return f"the harness loaded {what}: {json.dumps(listed)}"
    return None


def event_of(line: bytes) -> dict[str, Any] | None:
    """The event one line of the stream holds, or None where it holds none."""
    try:
        event = json.loads(line.decode("utf-8", errors="replace"))
    except ValueError:
        return None
    return event if isinstance(event, dict) else None


class Stream:
    """What the runner reads of a run's stream: the start report, the result, and
    what ends the run at once. *tools* are the run's, a confined run's by default."""

    def __init__(self, tools: tuple[str, ...] = RUN_TOOLS) -> None:
        self.tools = tools
        self.report: dict[str, Any] | None = None
        self.result: dict[str, Any] | None = None

    def take(self, line: bytes) -> str | None:
        """Read one line; the mismatch that ends the run, or None."""
        event = event_of(line)
        return None if event is None else self.heed(event)

    def heed(self, event: dict[str, Any]) -> str | None:
        """Read one event; the mismatch that ends the run, or None."""
        kind, subtype = event.get("type"), event.get("subtype")
        if kind == "system" and isinstance(subtype, str) and subtype.startswith("hook_"):
            return (
                f"the harness ran a hook ({event.get('hook_event')!r}, "
                f"{event.get('hook_name')!r}), and such a run loads none"
            )
        if self.report is None:
            if kind == "system" and subtype == "init":
                self.report = event
                return start_report_mismatch(event, self.tools)
            if kind != "system":
                return f"the harness reported {kind!r} before its start report"
            return None
        if kind == "result":
            self.result = event
        return None

    def output(self) -> str:
        """The agent's final message: the result's text, never a tool's."""
        text = (self.result or {}).get("result")
        return text if isinstance(text, str) else ""

    def refused_calls(self) -> list[dict[str, str]]:
        """The calls the harness refused, as it reports them."""
        denials = (self.result or {}).get("permission_denials")
        if not isinstance(denials, list):
            return []
        calls = []
        for denial in denials:
            if not isinstance(denial, dict):
                continue
            given = denial.get("tool_input")
            calls.append(
                {
                    "tool": str(denial.get("tool_name", "")),
                    "input": given if isinstance(given, str) else json.dumps(given),
                }
            )
        return calls
