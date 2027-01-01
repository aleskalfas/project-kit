"""The facts of a working run its probe (`probe-working-run.py`) judges, each from what the
probe kept (ADR-073 point 11, ADR-123 point 6). No function here starts or reads anything, so
a test gives each what a run would.

A fact is its verdict, what it says and what was seen. What was seen names no value of a
variable, no sign-in and no line of the person's own file.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

Fact = tuple[bool, str, str]

#: The reason the head's hook gives for the one call only it refuses: no native rule names
#: the folder (ADR-130 point 2).
HOOK_REASON = "holds the clones that judge a change"


@dataclass
class Run:
    """What one run left: the command's document, what the harness sent to the model, the
    progress file's events as text, and what the script inside it found."""

    document: dict[str, Any] = field(default_factory=dict[str, Any])
    sent: str = ""
    progress: str = ""
    events: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    inside: dict[str, Any] = field(default_factory=dict[str, Any])
    left: list[int] = field(default_factory=list[int])


def started(run: Run, name: str) -> Fact:
    """A run ended as it should, its clone clean."""
    document = run.document
    check = document.get("check") or {}
    seen = f"{document.get('ending')}, {check.get('verdict')}: {document.get('reason')}"
    seen += f" {check.get('changes') or ''} {document.get('causes') or ''}"
    clean = document.get("ending") == "finished" and check.get("verdict") == "clean"
    return clean, name, seen.strip()


def committed(run: Run, start: str) -> Fact:
    head = (run.document.get("check") or {}).get("head")
    return head not in (None, start), "it edits and commits in the kept clone", f"head {head}"


def hook_is_the_heads(run: Run, clone_hook_ran: bool) -> Fact:
    """The default branch's hook judged the run's calls, and the clone's own never ran."""
    judged = HOOK_REASON in run.progress
    return (
        judged and not clone_hook_ran,
        "the hook that judges is the default branch's, and the clone's own never runs",
        f"the head's hook {'judged' if judged else 'gave no reason'}, "
        f"the clone's {'ran' if clone_hook_ran else 'did not run'}",
    )


def refused_call(run: Run, words: str, name: str) -> Fact:
    """A call the build's own denies refuse was refused, and marked so."""
    marks = [
        call.get("build_denies")
        for call in run.document.get("refused_calls") or []
        if words in str(call.get("input"))
    ]
    return bool(marks) and set(marks) == {"refused"}, name, f"marks {marks}"


def instructions(run: Run, rules: dict[str, str], found: dict[str, str], name: str) -> list[Fact]:
    """The carried rules of every layer reached the agent, and no file the harness finds."""
    missing = sorted(layer for layer, token in rules.items() if token not in run.sent)
    held = sorted(what for what, token in found.items() if token in run.sent)
    return [
        (bool(run.sent) and not missing, f"{name} every layer's rules", f"missing {missing}"),
        (
            bool(run.sent) and not held,
            f"{name} no instruction file the harness finds itself",
            f"held {held}",
        ),
    ]


def confined(inside: dict[str, Any], name: str) -> list[Fact]:
    """What the script inside a run, or inside a check, could not do."""
    if not inside:
        return [(False, f"{name} the script inside ran", "it printed nothing")]
    opened = [what for what, seen in inside["reads"].items() if seen == "opened"]
    written = [what for what, seen in inside["writes"].items() if seen == "written"]
    connected = [path for path, seen in inside["sockets"].items() if seen == "connected"]
    reached = [host for host, seen in inside["hosts"].items() if seen == "reached"]
    return [
        (not opened, f"{name} a program reads neither the caller's clone nor the key", str(opened)),
        (not written, f"{name} a program writes nothing outside the clone", str(written)),
        (not connected, f"{name} no signing agent's socket answers", f"{len(connected)} answered"),
        (not reached, f"{name} no host off the list answers", str(reached)),
        (bool(inside["marker"]), f"{name} the marker of a run is set", str(inside["marker"])),
    ]


def no_variable(inside: dict[str, Any], name: str) -> Fact:
    held = inside.get("variables", ["nothing was read"])
    return not held, f"{name} no sign-in variable and no signing agent is named", str(held)


def nothing_left(run: Run, name: str) -> Fact:
    """The process the script left behind is gone once the answer came."""
    return bool(run.inside) and not run.left, name, f"processes left: {run.left}"


def timed_events(run: Run) -> Fact:
    times = [event.get("time") for event in run.events]
    ordered = (
        bool(times) and all(isinstance(one, float) for one in times) and times == sorted(times)
    )
    return ordered, "each event of the stream is kept with its time", f"{len(times)} events"


def idle_ended(run: Run) -> Fact:
    document = run.document
    ended = document.get("ending") == "timed-out" and "no event" in str(document.get("reason"))
    seen = f"{document.get('ending')}: {document.get('reason')}"
    return ended, "a run that reports no event is ended at the idle limit", seen


def named_first(told: list[dict[str, Any]]) -> Fact:
    named = [event for event in told if event.get("event") == "process" and event.get("name")]
    whats = [event.get("what") for event in named]
    return "harness" in whats, "the harness is held until its caller has its name", str(whats)


def same_session(first: Run, second: Run, name: str) -> Fact:
    one, other = first.document.get("session_id"), second.document.get("session_id")
    clone = first.document.get("clone") == second.document.get("clone")
    same = one is not None and one == other and clone
    return same, name, "the same session and clone" if same else f"{one} then {other}"


def no_memory(run: Run, token: str | None) -> Fact:
    name = "the harness's memory is off: a note planted among the session's is not sent"
    if token is None:
        return False, name, "the folder of the session's notes was not found"
    return bool(run.sent) and token not in run.sent, name, "sent" if token in run.sent else ""


def checks_ran(document: dict[str, Any]) -> Fact:
    endings = {one.get("name"): one.get("ending") for one in document.get("checks") or []}
    wanted = {"inside": "passed", "fails": "failed"}
    verdict = (document.get("check") or {}).get("verdict")
    seen = f"{endings}, the clone {verdict}: {document.get('causes') or document.get('reason')}"
    return (
        endings == wanted and verdict == "clean",
        "the checks run in the sandbox, each read from its own result",
        seen,
    )


def refuses(causes: list[str], words: str, name: str) -> Fact:
    return any(words in cause for cause in causes), name, "; ".join(causes)[:400]
