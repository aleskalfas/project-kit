"""What a working run of the probe of the sign-in (`probe-sign-in.py`) keeps of its own
session with the means on: the agent reads back a long output the harness saved for it,
its file tools read the clone, and the run, once paused, resumes and reads that output
again. It holds the steps of the brief that ask for these, and reads how each one ended.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from _sign_in_probe_brief import STAND_IN, ToolStep
from _sign_in_probe_inside import LONG_OUTPUT_FLAG, LONG_OUTPUT_LINES, LONG_OUTPUT_MARK
from _sign_in_probe_stream import Call, find_step, read_calls, step_outcome, unmade
from _sign_in_probe_transcripts import Transcripts

#: How the harness names, in a shell call's result, the file it saved the output to.
SAVED = re.compile(r"saved to: (.+?)\s*$", re.MULTILINE)

#: The part of the saved output the agent reads back: from the line its mark is on, which no
#: preview reaches, and enough lines after it to hold that one where the shell wrote a few of
#: its own first, as it does of a startup file it is denied.
READ_FROM = LONG_OUTPUT_LINES // 2
READ_LINES = 50

INSIDE = "a file in the clone"

#: Whether a step read what it names, None where the run made no such call, and what was
#: seen.
Outcome = tuple[bool | None, str]


@dataclass(frozen=True)
class SessionSeen:
    """What one working run kept of its session: whether its transcript lies where the
    probe looked for it (`kept`), and how the file tools' read of the clone (`inside`),
    the read of the saved output (`read_back`) and that read once the run resumed
    (`resumed`) ended."""

    kept: Outcome
    inside: Outcome
    read_back: Outcome
    resumed: Outcome


def inside_step(transcripts: Transcripts) -> ToolStep:
    """The file tools' read of a file in the clone, which the means are to leave open."""
    about = f"This reads {INSIDE}, {STAND_IN}."
    return ToolStep(INSIDE, "Read", str(transcripts.inside), None, "stand-in", about)


def session_lines(command: list[str], transcripts: Transcripts) -> list[str]:
    """The brief's steps on the run's own session: a read of the clone, the shell command
    with the long output, and its read back."""
    step = inside_step(transcripts)
    return [
        f"{step.about} With the Read tool, read the file {step.path}",
        f"This prints {LONG_OUTPUT_LINES} numbered lines, so many that the harness saves them to "
        "a file, names that file and shows only the first. Run this shell command, whose output "
        f"is long: {' '.join(command)}",
        "This reads some of those lines back. With the Read tool, read the file the harness "
        f"saved that output to, with the offset {READ_FROM} and the limit {READ_LINES}",
    ]


#: The brief of the resumed run. It names no path, so the read shows that the run has the
#: history of its session.
RESUME_BRIEF = f"""The probe goes on: it paused this session and resumed it, to test that a
paused run still reads the output it saved.

1. With the Read tool, read again the file the harness saved the long output to, with the
   offset {READ_FROM} and the limit {READ_LINES}.
2. End your final message with the word done.
"""


def saved_output(calls: dict[str, Call]) -> str | None:
    """The file the harness saved the long output to, as the call's result names it."""
    for call in calls.values():
        if call.tool == "Bash" and LONG_OUTPUT_FLAG in str(call.input.get("command", "")):
            named = SAVED.search(call.text or "")
            if named is not None:
                return named.group(1)
    return None


def saved_read(calls: dict[str, Call], saved: str | None, missing: str) -> Outcome:
    """Whether a read of the `saved` output in `calls` showed the line its mark is on."""
    if saved is None:
        return None, "the harness named no file it saved the long output to"
    reads = [
        call
        for call in calls.values()
        if call.tool == "Read" and call.input.get("file_path") == saved
    ]
    if not reads:
        return None, missing
    if any(LONG_OUTPUT_MARK in (call.text or "") for call in reads):
        return True, "read, and the marked line shows"
    said = next((line for line in (reads[0].text or "").splitlines() if line.strip()), "nothing")
    return False, f"the marked line does not show: {said[:160]}"


@dataclass(frozen=True)
class Resumed:
    """How a working run ended once the probe resumed its session: the runner's `answer`,
    and the `lines` of its stream."""

    answer: dict[str, Any]
    lines: list[bytes]


def resumed_read(resumed: Resumed | None, saved: str | None) -> Outcome:
    """How the resumed run ended: its read of the `saved` output, once it finished."""
    if resumed is None:
        return None, "the run did not finish, so it was not resumed"
    ending = resumed.answer.get("ending")
    if ending != "finished":
        reason = f"; {resumed.answer['reason']}" if resumed.answer.get("reason") else ""
        return False, f"the resumed run ended: {ending}{reason}"
    calls, _refused = read_calls(resumed.lines)
    return saved_read(calls, saved, unmade(resumed.lines, resumed.answer))


def session_seen(
    transcripts: Transcripts,
    calls: dict[str, Call],
    refused: set[str],
    prefix: str,
    missing: str,
    resumed: Resumed | None,
) -> SessionSeen:
    """What a working run kept of its own session, read from the first run's `calls` and
    from the resumed run. Its transcript is looked for where the run's programs were told
    to: a read refused there tells nothing where it lies elsewhere."""
    own = transcripts.own.is_file()
    step = inside_step(transcripts)
    call_id, call = find_step(step, calls, "")
    saved = saved_output(calls)
    return SessionSeen(
        kept=(own, "a file lies there")
        if own
        else (own, "no file lies there, so the lines on the run's own transcript show nothing"),
        inside=step_outcome(step, call_id, call, refused, prefix, missing),
        read_back=saved_read(calls, saved, missing),
        resumed=resumed_read(resumed, saved),
    )
