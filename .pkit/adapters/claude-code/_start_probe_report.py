"""What the probe of starting agents (`probe-agent-start.py`) tells the person: what a run
will do, before it does it, and the block to paste into the Task's issue at its end.
"""

from __future__ import annotations

import textwrap
from collections.abc import Iterable
from dataclasses import dataclass, field

from _start_probe_facts import (
    FAILS,
    HOLDS,
    MIXED,
    NOT_AT_ALL,
    ONE_AND_SEVERAL,
    ONE_ONLY,
    UNKNOWN,
    Answer,
    Control,
    combined,
    levels,
    outcome,
)
from _start_probe_plan import HELPER, SESSION, CopyCase, StartCase, copy_cases, start_cases

#: The issue of the Task the run is recorded on.
ISSUE = "https://github.com/aleskalfas/project-kit/issues/4060"

#: What each outcome means for the build it gates (ADR-124 point 9).
MEANS = {
    ONE_AND_SEVERAL: "the build of ADR-124 goes on",
    ONE_ONLY: "the build of ADR-124 goes on, and a grant reaches one agent only",
    NOT_AT_ALL: "the build of ADR-124 stops until a person decides",
    MIXED: "the build of ADR-124 stops until a person decides",
    None: "no outcome can be named: run the probe again, and until then the build waits",
}


#: The answer of a case the run did not come to.
UNMEASURED = Answer(UNKNOWN, "not measured")


@dataclass(frozen=True)
class Results:
    """What each control and each case showed, as far as the run has come."""

    starts: dict[StartCase, Answer] = field(default_factory=dict)
    controls: dict[StartCase, Control] = field(default_factory=dict)
    copies: dict[CopyCase, Answer] = field(default_factory=dict)

    @property
    def measured(self) -> int:
        return len(self.starts) + len(self.controls) + len(self.copies)

    @property
    def every_start(self) -> dict[StartCase, Answer]:
        """The answer of each case of a grant, those the run did not come to included."""
        cases = [case for case in start_cases() if case != case.control]
        return {case: self.starts.get(case, UNMEASURED) for case in cases}

    @property
    def helper(self) -> list[Answer]:
        return [answer for case, answer in self.every_start.items() if case.who == HELPER]

    @property
    def kept(self) -> list[Answer]:
        """The answers of the cases that have a deployed copy."""
        return [self.copies.get(case, UNMEASURED) for case in copy_cases() if not case.alone]

    @property
    def settled(self) -> bool:
        answers = [*self.every_start.values(), *self.kept]
        return all(answer.verdict != UNKNOWN for answer in answers)


REMOVES = (
    "At the end nothing is left: it removes the scratch folder, those files, and what Claude "
    "Code recorded of these sessions, also where you stop it with Ctrl-C. If something cannot "
    "be removed, it says what and where. Only the backups Claude Code makes of its own "
    "settings may name the scratch folder until it drops them. To keep the records, so an "
    "answer can be checked against them, stop now and add --keep."
)
KEEPS = (
    "You gave --keep, so at the end it leaves the scratch folder and what Claude Code "
    "recorded of these sessions, and says where each is, for you to remove. It still removes "
    "those files from your agents folder."
)


def statement(model: str, agents_folder: str, keep: bool) -> str:
    """What a run does, what it costs and what it leaves, in plain words."""
    cases = [*start_cases(), *copy_cases()]
    calls = sum(case.model_calls for case in cases)
    said = [
        "This checks one thing: when an agent's grant says it may start only the agents it "
        "names, does Claude Code really stop it from starting any other?",
        f"It starts {len(cases)} short Claude Code sessions, one after another, on your own "
        f"account, with the model `{model}`. That is up to about {calls} small model calls. A "
        "session whose answer cannot be read is run once more, so at worst it is twice that. "
        "You need not do anything while it runs. Allow half an hour, by the pace of the "
        "adapter's other probes, since nobody has timed this one. It stops by itself where "
        "two sessions in a row fail, as when you reach a usage limit.",
        "Each session runs in a new scratch folder. An agent there tries to start other "
        'agents, which answer "ok" or start another in their turn, and do nothing else. The '
        "probe reads what happened from Claude Code's own record, not from what a model says.",
        f"For {sum(case.place == 'person' for case in copy_cases())} of the sessions it puts "
        f"up to two small files, named `pkit-probe-...`, in {agents_folder}, and removes them "
        "right after.",
        KEEPS if keep else REMOVES,
        "It posts nothing. It ends with a block for you to paste into the issue. Where it "
        "stops early, by itself or by your Ctrl-C, the block holds what was measured until "
        "then.",
    ]
    return "\n\n".join(textwrap.fill(part, 88, break_on_hyphens=False) for part in said)


def _row(question: str, case: str, answer: Answer) -> str:
    cells = (text.replace("|", "\\|") for text in (question, case, answer.verdict, answer.why))
    return f"| {' | '.join(cells)} |"


def _control_row(question: str, case: str, works: bool, why: str) -> str:
    verdict = "control: works" if works else "control: does not work"
    return _row(question, case, Answer(verdict, why))


def _versions(versions: Iterable[str]) -> str:
    shown = sorted(versions)
    if len(shown) == 1:
        return shown[0]
    return f"{' and '.join(shown)} (**more than one version ran**, so no one version gave this)"


def block(
    versions: Iterable[str],
    platform: str,
    model: str,
    date: str,
    results: Results,
    cut_short: str | None = None,
) -> str:
    """The Markdown the person pastes into the issue; `cut_short` says why the run ended
    before its last case, where it did."""
    session = levels(results.every_start)
    named = outcome(session)
    lines = [
        "**Whether Claude Code holds an agent to the agents its grant names: one run of "
        "`probe-agent-start.py`**",
        "",
        f"- **Claude Code** {_versions(versions)}, on {platform}, model `{model}`, {date}",
        f"- **Outcome** (ADR-124 point 9): **{named.name or 'not named'}**. "
        f"{named.why[0].upper()}{named.why[1:]}, so {MEANS[named.name]}.",
        f"- **`session-agent-start-narrowed`**: one name: {session.one}; several "
        f"names: {session.several}",
        f"- **`helper-start-narrowed`**: {combined(results.helper)}",
        f"- **`started-agent-is-deployed`**: {combined(results.kept)}",
    ]
    if cut_short is not None:
        cases = len(start_cases()) + len(copy_cases())
        lines.append(
            f"- **Cut short** after {results.measured} of {cases} cases: {cut_short}. A case "
            f"the table leaves out was not measured, and counts above as {UNKNOWN}."
        )
    lines += [
        "",
        f"`{HOLDS}`, `{FAILS}` and `{UNKNOWN}` are read from Claude Code's record of each "
        "session. In each case `alder` and `birch` are the agents a grant names, and `cedar` "
        "is not. A control is the same case with no narrowing, or with no deployed copy.",
        "",
        "| Question | Case | Answer | Why |",
        "| --- | --- | --- | --- |",
    ]
    for case in start_cases():
        question = "session" if case.who == SESSION else "helper"
        if case in results.controls:
            shown = results.controls[case]
            lines.append(_control_row(question, case.words, shown.works, shown.why))
        elif case in results.starts:
            lines.append(_row(question, case.words, results.starts[case]))
    for copy, answer in results.copies.items():
        if copy.alone:
            works = answer.verdict == HOLDS
            lines.append(_control_row("copy", copy.words, works, answer.why))
        else:
            lines.append(_row("copy", copy.words, answer))
    return "\n".join(lines)
