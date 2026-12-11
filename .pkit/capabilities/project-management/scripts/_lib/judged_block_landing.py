"""What the landing command makes of the person's rulings on judged blocks
([project-management:DEC-091-judged-blocks] point 5).

`_lib.judged_blocks` keeps the form of a contest and a ruling, and tells where they
leave each `[block]` finding of a verdict. This module decides what that means for a
landing:

- which reviewers that requested changes hand the PR back to the builder, which
  wait on the person's ruling, and which a ruling for the builder lets pass
  (`sorted_by_ruling`);
- whether a run authorised up front found each ruling it would merge past when it
  started (`Found`, `unfound`), as it must have found a `[person]` finding's verdict
  (DEC-055 point 3);
- the `--bypass-reviewer` flags, and their reason naming each ruling, that the
  landing command passes `done-work` (`override_argv`, DEC-050 point 1);
- the words the landing command says each of these in.

Pure: no `gh` call. `land-work` reads the pull request's comments, hands them in, and
keeps the stops, the holds and the call of `done-work`.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

try:
    import judged_blocks  # type: ignore[import-not-found]
    from agent_verdicts import (  # type: ignore[import-not-found]
        TAG_BLOCK,
        Verdict,
        all_verdicts,
        read_marker,
        tagged,
    )
    from friction_answers import shown  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    from _lib import judged_blocks  # type: ignore[no-redef]
    from _lib.agent_verdicts import (  # type: ignore[no-redef]
        TAG_BLOCK,
        Verdict,
        all_verdicts,
        read_marker,
        tagged,
    )
    from _lib.friction_answers import shown  # type: ignore[no-redef]


@dataclass(frozen=True)
class Ruled:
    """A reviewer whose CHANGES_REQUESTED the person's rulings let pass: every `[block]`
    finding of its verdict that stands for the head is a judged block a ruling for the
    builder names (DEC-091 point 5)."""

    reviewer: str
    rulings: tuple[judged_blocks.Said, ...]


@dataclass(frozen=True)
class Found:
    """What a run authorised up front found on the PR when it started: every verdict,
    and every contest and ruling of a judged block. A finding to judge, or a ruling,
    that it did not find came after the authorisation (DEC-055 point 3)."""

    verdicts: frozenset[Verdict]
    said: frozenset[judged_blocks.Said]

    @classmethod
    def of(cls, comments: list[object]) -> Found:
        """What the PR's `comments` (`gh pr view --json comments`) hold. A verdict, or
        a ruling, is the one found only when every word of its comment, its author's
        name and its time are the same, so one edited or posted since is another."""
        return cls(frozenset(all_verdicts(comments)), frozenset(judged_blocks.read(comments)))


def holds_judged_block(bodies: Iterable[str]) -> bool:
    """Whether any verdict in `bodies` holds a judged block, so that the PR's contests
    and rulings bear on it."""
    return any(finding.judged for body in bodies for finding in tagged(body, TAG_BLOCK))


def standings(
    bodies: Mapping[str, str], comments: list[object]
) -> dict[str, tuple[judged_blocks.Standing, ...]]:
    """Each `[block]` finding of each verdict in `bodies` (reviewer → the
    CHANGES_REQUESTED that stands for the head), with where the contests and rulings
    among the PR's `comments` leave it. A ruling names one finding at its verdict's
    head, so it counts only while that verdict stands."""
    said = judged_blocks.read(comments)
    return {
        name: judged_blocks.standing(name, read_marker(body)[1], body, said)
        for name, body in bodies.items()
    }


def standing_line(one: judged_blocks.Standing) -> str:
    """A `[block]` finding's first line, with where a contest or a ruling leaves it."""
    first = shown(one.finding.first_line)
    reason = shown(one.said.reason) if one.said is not None else ""
    if one.state == judged_blocks.CONTESTED:
        return f'{first} — contested, waiting on the person\'s ruling: "{reason}"'
    if one.state == judged_blocks.RULED_FOR_BUILDER:
        return f'{first} — ruled for the builder: "{reason}"'
    if one.state == judged_blocks.RULED_UPHELD:
        return f'{first} — upheld by the person\'s ruling: "{reason}"'
    return first


def sorted_by_ruling(
    requested: list[str], standings: Mapping[str, tuple[judged_blocks.Standing, ...]]
) -> tuple[list[str], list[str], tuple[Ruled, ...]]:
    """The reviewers that requested changes, by what their `[block]` findings ask: a
    fix of the builder, where one is to fix or a ruling upheld it, or where the verdict
    holds no `[block]` finding at all; the person's ruling, where the rest are
    contested; nothing more, where a ruling for the builder names each (DEC-091
    point 5)."""
    to_fix: list[str] = []
    waiting: list[str] = []
    ruled: list[Ruled] = []
    for name in requested:
        states = standings.get(name, ())
        if not states or any(
            one.state in (judged_blocks.TO_FIX, judged_blocks.RULED_UPHELD) for one in states
        ):
            to_fix.append(name)
        elif any(one.state == judged_blocks.CONTESTED for one in states):
            waiting.append(name)
        else:
            ruled.append(Ruled(name, tuple(one.said for one in states if one.said is not None)))
    return to_fix, waiting, tuple(ruled)


def ruled_names(ruled: tuple[Ruled, ...]) -> str:
    """`code-reviewer`, or `a and b`: the reviewers the rulings let pass."""
    names = [shown(one.reviewer) for one in ruled]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def waiting(names: list[str], pr_number: int) -> str:
    """The stop of a run whose reviewers in `names` wait on the person's ruling."""
    one = len(names) == 1
    return (
        f"review: waiting on the person's ruling — {' and '.join(names)} "
        f"{'has' if one else 'have'} a judged block the builder contested (above), with "
        f"no ruling posted; merge not started. Show the person each finding whole with "
        f"the builder's reason, and post their ruling with `rule-contest "
        f"{pr_number}` at their word"
    )


def approval(ruled: tuple[Ruled, ...]) -> str:
    """How the reviewers' approval stands where rulings let `ruled` pass."""
    return (
        f"all required verdicts approved but {ruled_names(ruled)}'s, which a ruling "
        "for the builder lets pass"
    )


def passed(ruled: tuple[Ruled, ...]) -> str:
    """How the review ended, as its last line says it."""
    if not ruled:
        return "all approved"
    return (
        f"all approved but {ruled_names(ruled)}, which a ruling for the builder lets pass (above)"
    )


def unfound(ruled: tuple[Ruled, ...], found: Found | None) -> str:
    """Why a run authorised up front holds on a ruling for the builder, as the `ready:`
    line says it, or "": the run did not find the ruling when it started, so the person
    authorised without knowing it, as with a `[person]` finding (DEC-055 point 3,
    DEC-091 point 5). `found` is None where the PR could not be read then."""
    if not ruled:
        return ""
    rulings = [ruling for one in ruled for ruling in one.rulings]
    if found is None:
        why = "the PR could not be read when this run started"
    elif all(ruling in found.said for ruling in rulings):
        return ""
    else:
        why = "a ruling came after this run's --yes was given"
    return (
        f"; held for the merge past {ruled_names(ruled)} by a ruling for the "
        f"builder (above): {why}, so the --yes does not cover it"
    )


def uncovered(ruled: tuple[Ruled, ...]) -> str:
    """What an authorisation for an earlier head never covers at a later one, or ""."""
    return f"a merge past {ruled_names(ruled)} by a ruling for the builder" if ruled else ""


def override_argv(ruled: tuple[Ruled, ...]) -> list[str]:
    """The flags that have `done-work` override each reviewer `ruled` names, through
    its own `--bypass-reviewer`, with a reason naming each ruling (DEC-091 point 5)."""
    if not ruled:
        return []
    argv: list[str] = []
    for one in ruled:
        argv += ["--bypass-reviewer", one.reviewer]
    return [*argv, "--bypass-reviewer-reason", _override_reason(ruled)]


def _override_reason(ruled: tuple[Ruled, ...]) -> str:
    """The reason `done-work` records in each override's audit: every ruling that lets a
    reviewer pass, with the person's reason and the comment that holds it, so the audit
    names the ruling (DEC-091 point 5). done-work takes one reason for every reviewer it
    overrides in a run, so each names its reviewer."""
    return "; ".join(
        f"{ruling.block.reviewer}'s judged block ruled for the builder (project-management "
        f"DEC-091, {ruling.url or 'on the PR'}): {ruling.reason}"
        for one in ruled
        for ruling in one.rulings
    )
