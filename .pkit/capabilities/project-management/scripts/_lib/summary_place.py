"""Where owner summaries live, which the person chooses at the seats' setup (DEC-095).

[project-management:DEC-086-owner-summary] point 4 keeps the summary of each
Task's owner on its seat's label or in a block of its description.
[project-management:DEC-095-state-issues-hidden-by-lock] point 2 has the
seats' setup ask the person which, in its one question, saying what each
gives. The read of rights only advises that choice, and never makes it.

:func:`describe` gives the question's lines on the two places, and
:func:`choose` takes the place: the one ``--owner-summaries`` names, else, with
``--yes``, the one the topology records, else the person's answer at a
terminal, which also authorises the setup.
"""

from __future__ import annotations

import sys

from _lib import consent
from _lib import instance_ownership as ownership

#: The places, as the topology records them and ``--owner-summaries`` names them.
PLACES = (ownership.SUMMARY_SEAT_LABEL, ownership.SUMMARY_DESCRIPTION)

#: What each place gives the person, and what it costs (DEC-086, "Why a label
#: where it can be created, and the description otherwise").
_GIVES = {
    ownership.SUMMARY_SEAT_LABEL: (
        "on the seats' labels: GitHub's list of issues shows each Task's owner and filters",
        "by it, and a summary's write never touches a Task's description. It needs each",
        "seat's label, which creating takes a right on the repository",
    ),
    ownership.SUMMARY_DESCRIPTION: (
        "in a block of each Task's description: it needs no label, so it works in every",
        "repository. GitHub's list does not show it, a person's edit made as pkit writes",
        "the block may be lost, and writing it on a Task another opened takes the right to",
        "edit others' issues",
    ),
}


def describe(recorded: str | None, given: str | None) -> list[str]:
    """The question's lines on where owner summaries live: what each place
    gives, which one the topology records now, and which ``given`` names."""
    lines = [
        "",
        f"  where owner summaries live (DEC-086 point 4, DEC-095), recorded now: "
        f"{recorded or 'nowhere'}",
    ]
    for place in PLACES:
        first, *rest = _GIVES[place]
        lines.append(f"    {place}, {first}")
        lines += [f"      {line}" for line in rest]
    if recorded is not None:
        lines.append(
            f"    choosing the other place leaves the summaries written under {recorded} as they "
            "are, and pkit no longer reads them"
        )
    if given is not None:
        lines.append(f"    chosen: {given}")
    lines += [
        "    then: record the place, and write or clear the summary of every open issue of",
        "    work, from its comments",
    ]
    return lines


def choose(given: str | None, recorded: str | None, *, yes: bool, verb: str) -> str | int:
    """The place owner summaries are to live, once the setup is authorised,
    or the exit code to stop with.

    ``given`` is the place ``--owner-summaries`` names, which the setup takes
    on the person's yes. Without one, ``--yes`` takes the place the topology
    records, and refuses where it records none, and at a terminal the person
    types the place, which authorises the setup too. Off a terminal, without
    ``--yes``, nobody is there to choose."""
    if given is not None:
        stop = consent.authorise("Proceed? [y/N] ", yes=yes, step="Setting up the seats", verb=verb)
        return given if stop is None else stop
    if yes:
        if recorded is not None:
            return recorded
        return _refuse("no terminal is asked under --yes")
    if not consent.at_a_terminal():
        return _refuse("no terminal is here to ask them")
    try:
        reply = input(f"Owner summaries on {' or '.join(PLACES)}? [{'/'.join(PLACES)}/N] ")
    except EOFError:
        reply = ""
    if reply.strip().lower() in PLACES:
        return reply.strip().lower()
    print("aborted.", file=sys.stderr)
    return 0


def _refuse(why: str) -> int:
    print(
        f"[refused] where owner summaries live is the person's to choose, and {why}. Nothing "
        "was changed.\n"
        f"  → on their choice, run this again with --owner-summaries={PLACES[0]} or "
        f"--owner-summaries={PLACES[1]}, and --yes",
        file=sys.stderr,
    )
    return consent.REFUSED
