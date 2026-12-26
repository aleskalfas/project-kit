"""A made harness for a looking run, and the stream it reports one in (ADR-126).

The stream's shape is Claude Code 2.1.358's, from runs with a picture in the folder, cut to
what the runner reads and what lies beside it. `{folder}` in it stands for the run's
folder, which the harness puts in, since the backbone makes a fresh one for each run.
"""

from __future__ import annotations

import json
import stat
import sys
from pathlib import Path
from typing import Any

VERSION = "2.1.358"

# It answers `--version`, records how it was started and what its folder held, prints the
# stream the test wrote beside it (a `SLEEP n` line waits), and exits.
_HARNESS = f"""
import json, os, sys, time
here = os.path.dirname(os.path.abspath(sys.argv[0]))
if sys.argv[1:] == ["--version"]:
    print("{VERSION} (Claude Code)")
    sys.exit(0)
folder = os.getcwd()
held = {{name: open(name, "rb").read().decode("latin-1") for name in os.listdir(folder)}}
record = {{"argv": sys.argv[1:], "env": dict(os.environ), "folder": folder,
          "brief": sys.stdin.read(), "held": held}}
open(os.path.join(here, "record.json"), "w").write(json.dumps(record))
for line in open(os.path.join(here, "stream.jsonl"), encoding="utf-8"):
    if line.startswith("SLEEP"):
        sys.stdout.flush()
        time.sleep(float(line.split()[1]))
        continue
    sys.stdout.write(line.replace("{{folder}}", folder))
sys.stdout.flush()
print("a warning", file=sys.stderr)
sys.exit(int(open(os.path.join(here, "exit")).read()))
"""

START: dict[str, Any] = {
    "type": "system",
    "subtype": "init",
    "cwd": "{folder}",
    "session_id": "s-1",
    "tools": ["Read"],
    "mcp_servers": [],
    "model": "claude-x",
    "permissionMode": "dontAsk",
    "slash_commands": [],
    "apiKeySource": "none",
    "claude_code_version": VERSION,
    "agents": ["claude", "Explore"],
    "skills": [],
    "plugins": [],
}
HOOK = {"type": "system", "subtype": "hook_started", "hook_name": "h", "hook_event": "SessionStart"}

#: What the agent says at the end of a run: the words a withheld answer must never carry.
SAW = "A round gauge with a scale from 0 to 16 bar."


def said(*blocks: dict[str, Any], **event: Any) -> dict[str, Any]:
    """An agent's message, made of *blocks*."""
    message = {"model": "claude-x", "type": "message", "role": "assistant", "content": [*blocks]}
    return {"type": "assistant", "message": message, "parent_tool_use_id": None, **event}


def call(path: Any, call_id: str = "t-1", tool: str = "Read") -> dict[str, Any]:
    """The agent's call of *tool* on *path*."""
    given = {"file_path": path}
    return said({"type": "tool_use", "id": call_id, "name": tool, "input": given})


def ran(call_id: str = "t-1") -> dict[str, Any]:
    """The result of a call that ran."""
    block = {"tool_use_id": call_id, "type": "tool_result", "content": "1\tA TOOL'S RESULT"}
    return {"type": "user", "message": {"role": "user", "content": [block]}}


def refused(call_id: str = "t-1") -> list[dict[str, Any]]:
    """A call the harness refused, as it reports one."""
    told = "it is outside the working folder"
    block = {"type": "tool_result", "content": told, "is_error": True, "tool_use_id": call_id}
    return [
        {"type": "system", "subtype": "permission_denied", "tool_name": "Read", "message": told},
        {"type": "user", "message": {"role": "user", "content": [block]}},
    ]


def denial(path: str, call_id: str = "t-1", tool: str = "Read") -> dict[str, Any]:
    """The end's line of a call the harness refused."""
    return {"tool_name": tool, "tool_use_id": call_id, "tool_input": {"file_path": path}}


def end(*denials: dict[str, Any], **event: Any) -> dict[str, Any]:
    """The end of the run, with the calls refused in it."""
    return {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "result": SAW,
        "permission_denials": [*denials],
        **event,
    }


#: A run that opened the picture it was handed, and did nothing else.
CLEAN: tuple[Any, ...] = (
    START,
    said({"type": "thinking", "thinking": ""}),
    call("{folder}/picture.png"),
    {"type": "rate_limit_event", "rate_limit_info": {"status": "allowed"}},
    ran(),
    said({"type": "text", "text": SAW}),
    end(),
)


def make(folder: Path, events: tuple[Any, ...] = CLEAN, exit_code: int = 0) -> None:
    """The harness in *folder*, a folder of the run's PATH, and the stream it prints: each
    of *events* an object, or a line as it stands."""
    folder.mkdir(parents=True, exist_ok=True)
    script = folder / "claude"
    script.write_text(f"#!{sys.executable}\n{_HARNESS}", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    lines = [event if isinstance(event, str) else json.dumps(event) for event in events]
    (folder / "stream.jsonl").write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
    (folder / "exit").write_text(str(exit_code), encoding="utf-8")


def record(folder: Path) -> dict[str, Any]:
    """How the harness in *folder* was started, and what its working folder held."""
    return json.loads((folder / "record.json").read_text(encoding="utf-8"))


def started(folder: Path) -> bool:
    return (folder / "record.json").exists()


def flag(recorded: dict[str, Any], name: str) -> str:
    """The value the command line gave the flag *name*."""
    assert name in recorded["argv"], recorded["argv"]
    return recorded["argv"][recorded["argv"].index(name) + 1]
