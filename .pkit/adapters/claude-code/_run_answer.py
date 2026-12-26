"""How the runner (`run-agent.py`) tells its caller that a run ended, or why none started:
the endings, the answer's document and the refusal every part of the runner raises.

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

from typing import Any

ANSWER_VERSION = 1
FINISHED = "finished"
NOT_STARTED = "not-started"
TIMED_OUT = "timed-out"
REFUSED = "refused"


class Refused(Exception):
    """The run is refused before it starts; the message is the reason."""


def answer(
    ending: str,
    *,
    exit_code: int | None = None,
    output: str = "",
    diagnostics: str = "",
    reason: str = "",
    confined: bool = False,
    refused_calls: list[dict[str, str]] | None = None,
    start_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "schema_version": ANSWER_VERSION,
        "ending": ending,
        "exit_code": exit_code,
        "output": output,
        "diagnostics": diagnostics,
        "reason": reason,
    }
    if confined:
        result["refused_calls"] = refused_calls or []
        result["start_report"] = start_report
    return result
