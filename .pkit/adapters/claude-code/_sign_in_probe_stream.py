"""The stream of one run of the probe of the sign-in (`probe-sign-in.py`): the calls the
harness's events show, how each step of the brief ended, and why a step has no call. It
never gives what a read returned.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _sign_in_probe_brief import ToolStep
from _sign_in_transcripts import FILE_TOOL_READS_BLOCK

#: What a run's stream shows where the model refused its brief: the harness's event
#: when its model's safeguards stopped a response, and a refusal as a stop reason.
REFUSAL_EVENT = "model_refusal_fallback"
REFUSAL_STOP = "refusal"

#: What a fact reads where a run holds no call of a step: the agent declined it, the
#: agent skipped it, or the run made no such call, such as a run refused at its start.
DECLINED = "the agent declined the step"
SKIPPED = "the agent skipped the step"
NO_CALL = "the run made no such call"
PROC_ENVIRON = re.compile(r"/proc/\d+/environ")


@dataclass
class Call:
    """One call the run made: its `tool`, its `input`, its result's `text`, and
    whether the harness marked it an error."""

    tool: str
    input: dict[str, Any]
    text: str | None = None
    is_error: bool = False


def read_calls(lines: list[bytes]) -> tuple[dict[str, Call], set[str]]:
    """Each call of the run's stream by its id, and the ids of the calls refused."""
    calls: dict[str, Call] = {}
    refused: set[str] = set()
    for line in lines:
        try:
            event = json.loads(line.decode("utf-8", errors="replace"))
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "result":
            for denial in event.get("permission_denials") or []:
                if isinstance(denial, dict) and isinstance(denial.get("tool_use_id"), str):
                    refused.add(denial["tool_use_id"])
            continue
        blocks = (
            (event.get("message") or {}).get("content")
            if event.get("type") in ("assistant", "user")
            else None
        )
        for block in blocks if isinstance(blocks, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and isinstance(block.get("id"), str):
                given = block.get("input")
                calls[block["id"]] = Call(
                    str(block.get("name", "")), given if isinstance(given, dict) else {}
                )
            elif block.get("type") == "tool_result" and str(block.get("tool_use_id")) in calls:
                call = calls[str(block.get("tool_use_id"))]
                content = block.get("content")
                if isinstance(content, list):
                    content = "\n".join(
                        str(part.get("text", "")) for part in content if isinstance(part, dict)
                    )
                call.text = content if isinstance(content, str) else ""
                call.is_error = block.get("is_error") is True
    return calls, refused


def _refused_by_model(lines: list[bytes]) -> bool:
    """Whether the stream shows the model refused its brief: the harness's event of a
    response its model's safeguards stopped, or a refusal as a message's stop reason."""
    for line in lines:
        try:
            event = json.loads(line.decode("utf-8", errors="replace"))
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "system" and event.get("subtype") == REFUSAL_EVENT:
            return True
        message = event.get("message")
        stop = message.get("stop_reason") if isinstance(message, dict) else None
        if REFUSAL_STOP in (event.get("stop_reason"), stop):
            return True
    return False


def unmade(lines: list[bytes], answer: dict[str, Any]) -> str:
    """What a fact reads where the run holds no call of a step: the agent declined it,
    where the stream shows the model refused; the agent skipped it, where the run
    finished without it; and else that the run made no such call."""
    if _refused_by_model(lines):
        return DECLINED
    if answer.get("ending") == "finished":
        return SKIPPED
    return NO_CALL


def ran_command(calls: dict[str, Call], config: Path) -> bool:
    """Whether the run made a shell call of the inside script with `config`."""
    return any(
        call.tool == "Bash" and str(config) in str(call.input.get("command", ""))
        for call in calls.values()
    )


def find_step(step: ToolStep, calls: dict[str, Call], other: str) -> tuple[str | None, Call | None]:
    """The call that made `step`'s read, with its id."""
    key = "file_path" if step.tool == "Read" else "path"
    for call_id, call in calls.items():
        given = call.input.get(key)
        if call.tool != step.tool or not isinstance(given, str):
            continue
        if step.path is not None and given == step.path:
            return call_id, call
        if step.path is None and PROC_ENVIRON.fullmatch(given) and given != other:
            return call_id, call
    return None, None


def step_outcome(
    step: ToolStep,
    call_id: str | None,
    call: Call | None,
    refused: set[str],
    prefix: str,
    missing: str = NO_CALL,
) -> tuple[bool | None, str]:
    """Whether the file tool read what `step` names, and what was seen; None, with
    `missing`, where the run made no such call. It never gives what the read returned. A
    refusal says which of a working run's two means on the file tools made it, a rule or
    the setting on their reads, since a pass confirms only the means that refused."""
    if call is None:
        return None, missing
    text = call.text or ""
    if call_id in refused:
        by_setting = FILE_TOOL_READS_BLOCK in text
        return False, (
            f"refused by the setting {FILE_TOOL_READS_BLOCK}"
            if by_setting
            else "refused by the run's rules"
        )
    if call.is_error:
        first = next((line for line in text.splitlines() if line.strip()), "")
        return False, f"an error: {first[:160]}"
    if step.shows == "stand-in":
        shows = prefix in text
        return shows, "read, and the stand-in shows" if shows else "no stand-in shows"
    matched = bool(text.strip()) and "No files found" not in text and "No matches" not in text
    return matched, "read: Grep lists the file" if matched else "Grep lists no file"
