"""Each sign a program reads in a change, and whether it holds the merge or marks it
(ADR-126 point 5; COR-082 points 2 to 4).

A sign is a fact, never a judgement: whether the change is right is its reviewers' to say.
One that cannot be read holds the merge at every step, since nobody knows what it hides.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from project_kit.delegation import agent_signs, config_signs, permission_signs, project_signs
from project_kit.delegation.compared import Compared, Look, compared, listed
from project_kit.delegation.setting import Stops
from project_kit.friction_git import FrictionCheckError

#: Each sign, a value of the document's `sign`.
SETTING_RAISED = "setting-raised"
DEFAULT_BRANCH = "default-branch"
RELEASE = "release"
CONSENT = "consent"
PLACE_LOST = "place-lost"
VERSION_TARGET = "version-target"
DECISION = "decision"
PACKAGE = "package"
AGENT_TOOL = "agent-tool"
AGENT_WRITES = "agent-writes"
PERMISSION = "permission"
HARNESS = "harness"

#: How many things found a sentence names before it counts the rest.
_NAMED = 5


@dataclass(frozen=True)
class Sign:
    """A sign found in a change, or one that could not be `read`."""

    sign: str
    read: bool
    says: str  # one sentence a stop can show
    what: tuple[str, ...]  # each thing found, or each reason it could not be read


@dataclass(frozen=True)
class _Kind:
    """A sign's name, and what it says a change does. `loosens` is false for one that waits
    for a person at every step."""

    sign: str
    does: str
    loosens: bool = False


_KINDS = (
    _Kind(SETTING_RAISED, "lets agents decide more in your place"),
    _Kind(DEFAULT_BRANCH, "changes which branch is the default one"),
    _Kind(RELEASE, "alters a file whose merge releases or publishes"),
    _Kind(CONSENT, "changes something only you say yes or no to"),
    _Kind(PLACE_LOST, "takes away a place where later changes are watched"),
    _Kind(VERSION_TARGET, "moves a version the project records"),
    _Kind(DECISION, "changes what the project decided"),
    _Kind(PACKAGE, "may bring in code from outside the project"),
    _Kind(AGENT_TOOL, "gives an agent more tools", loosens=True),
    _Kind(AGENT_WRITES, "lets an agent write more", loosens=True),
    _Kind(PERMISSION, "changes what agents may run or reach", loosens=True),
    _Kind(HARNESS, "changes what the program that runs the agents allows", loosens=True),
)

SIGNS = tuple(kind.sign for kind in _KINDS)

_Reader = Callable[[Compared, Look], None]


def _readers(head: str) -> dict[str, tuple[_Reader, ...]]:
    return {
        SETTING_RAISED: (config_signs.setting_raised,),
        DEFAULT_BRANCH: (config_signs.default_branch_changed,),
        RELEASE: (project_signs.releases,),
        CONSENT: (config_signs.marked_keys, agent_signs.chosen_agents),
        PLACE_LOST: (config_signs.marks_lost, permission_signs.descriptions_lost),
        VERSION_TARGET: (project_signs.versions_moved,),
        DECISION: (partial(project_signs.decisions, head=head),),
        PACKAGE: (project_signs.packages,),
        AGENT_TOOL: (agent_signs.tools_gained,),
        AGENT_WRITES: (agent_signs.writes_gained,),
        PERMISSION: (permission_signs.permissions_changed,),
        HARNESS: (permission_signs.harness_allows_more,),
    }


def read(root: Path, tip: str, landing: str, head: str) -> tuple[Sign, ...]:
    """Each sign the merge of `head` into `tip` shows, and each that cannot be read.
    `landing` is the tree that merge gives."""
    readers = _readers(head)
    found: list[Sign] = []
    with compared(root, tip, landing) as change:
        for kind in _KINDS:
            look = Look()
            for reader in readers[kind.sign]:
                try:
                    reader(change, look)
                except FrictionCheckError as exc:  # git failed, which gives no reading
                    look.unread.append(exc.message)
            found += _signs(kind, look)
    return tuple(found)


def _signs(kind: _Kind, look: Look) -> list[Sign]:
    signs: list[Sign] = []
    if look.found:
        what = tuple(look.found)
        says = f"This change {kind.does}: {_in_words(what)}."
        signs.append(Sign(kind.sign, True, says, what))
    if look.unread:
        why = tuple(dict.fromkeys(each.strip().rstrip(".") for each in look.unread))
        says = f"Whether this change {kind.does} cannot be read: {'; '.join(_few(why))}."
        signs.append(Sign(kind.sign, False, says, why))
    return signs


def _in_words(what: Sequence[str]) -> str:
    return listed(_few(what))


def _few(items: Sequence[str]) -> Sequence[str]:
    """The items a sentence names, and how many more there are."""
    if len(items) <= _NAMED:
        return items
    return [*items[:_NAMED], f"{len(items) - _NAMED} more"]


_LOOSENS = frozenset(kind.sign for kind in _KINDS if kind.loosens)


def holds(sign: Sign, stops: Stops) -> bool:
    """Whether a sign keeps the merge with a person where the stops stand at `stops`. One
    that does not marks the merge for the report."""
    return stops < Stops.OFF or not sign.read or sign.sign not in _LOOSENS
