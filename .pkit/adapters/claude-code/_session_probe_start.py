"""The session the probe of a session starts itself (`probe-session.py watch --start-claude`).

One headless Claude Code session, on the cheapest model and with two tools, whose shell runs the
probe's reading, and whose one helper's shell runs it too. It loads no settings file, no MCP
server and no skill, so its turns stay small, and the harness is given a limit of `BUDGET_USD`.
Its shell runs where the methodology's command runs: in the harness's sandbox on Linux, and
outside any sandbox on macOS (ADR-014 point 2).
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _probe_places import read_json

HARNESS = "claude"
MODEL = "haiku"
BUDGET_USD = "0.50"
#: How long the session may take.
SESSION_SECONDS = 900
#: How long the session lets one command run, in the milliseconds its shell tool takes.
COMMAND_MILLISECONDS = 300_000
#: What the harness answers once the session has ended, which stays on this machine.
ANSWER = "session-answer-of-the-harness.json"


@dataclass(frozen=True)
class Commands:
    """The shell commands the session runs: `background`, where there is one, before the
    session's own, and the helper's."""

    session: str
    helper: str
    background: str | None = None


def brief(commands: Commands) -> str:
    steps: list[str] = []
    if commands.background:
        steps.append(f"Run this command in the background: `{commands.background}`")
    steps.append(f"Run this command in the foreground: `{commands.session}`")
    steps.append(
        "Once it has ended, start one general-purpose subagent with the Agent tool, in the "
        'foreground. Give it this task: "Run this command with the Bash tool, in the foreground, '
        f"with a timeout of {COMMAND_MILLISECONDS} ms, and answer with the line it prints that "
        "starts with `helper:`, word for word. You cannot know that line without running the "
        f'command: `{commands.helper}`"'
    )
    steps.append(
        "Where the subagent answered no line that starts with `helper:`, it ran nothing: start "
        "one more with the same task."
    )
    steps.append("Answer `done`.")
    numbered = "\n".join(f"{number}. {step}" for number, step in enumerate(steps, 1))
    return (
        "Take these steps in order, and nothing else. Give each command to the shell exactly as "
        f"it stands, with a timeout of {COMMAND_MILLISECONDS} ms. Where one fails, go on with "
        f"the next step.\n\n{numbered}\n"
    )


def settings(folder: Path, scripts: list[Path], platform: str) -> dict[str, Any]:
    """The session's settings: the probe's own commands allowed, and the shell in the sandbox on
    Linux alone, which may write the probe's folder."""
    allowed = [f"Bash({sys.executable} {script} *)" for script in scripts]
    sandbox: dict[str, Any] = {"enabled": False}
    if platform == "linux":
        sandbox = {
            "enabled": True,
            "failIfUnavailable": True,
            "allowUnsandboxedCommands": False,
            "filesystem": {"allowWrite": [str(folder)]},
        }
    return {"permissions": {"allow": ["Agent", *allowed]}, "sandbox": sandbox}


def start(
    harness: str, folder: Path, commands: Commands, scripts: list[Path]
) -> subprocess.Popen[bytes]:
    """Start the session in a folder of its own inside `folder`."""
    workspace = folder / "workspace"
    workspace.mkdir()
    (folder / "brief.txt").write_text(brief(commands), encoding="utf-8")
    command = [harness, "-p", "--model", MODEL, "--max-budget-usd", BUDGET_USD]
    command += ["--tools", "Bash,Agent", "--permission-mode", "dontAsk", "--setting-sources", ""]
    command += ["--settings", json.dumps(settings(folder, scripts, sys.platform))]
    command += ["--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]
    command += ["--output-format", "json"]
    with (
        open(folder / "brief.txt", "rb") as given,
        open(folder / ANSWER, "wb") as answer,
        open(folder / "session.log", "wb") as log,
    ):
        return subprocess.Popen(command, cwd=workspace, stdin=given, stdout=answer, stderr=log)


def cost(folder: Path) -> str:
    """What the harness says the session took. Nothing else of its answer is shown."""
    answer = read_json(folder / ANSWER)
    if not isinstance(answer, dict) or "total_cost_usd" not in answer:
        return "the harness gave no account of the session"
    return f"the session took {answer.get('num_turns')} turns and ${answer['total_cost_usd']:.4f}"
