"""Each reviewer or reading a change takes from the merges to come, in this capability's
configuration or in what a component contributes
([project-management:DEC-109-merges-on-the-setting] point 5).

What a change adds is no loss: a reviewer, a rule that requires one, or a reading. What
cannot be read raises `Unread`.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from _lib import project_readings, required_reviewers, review_mode, settled_readings
from _lib.contribution_collector import list_registered_capabilities
from _lib.pr_review import local_baseline, remote_baseline
from _lib.reading_focuses import Focus
from _lib.review_contributions import (
    CONTRIBUTIONS_FILENAME,
    ContributionRule,
    one_rule_per_reviewer,
    parse_contributions,
)
from _lib.review_opt_outs import read_opt_outs
from _lib.tree_state import TreeState, Unread, written

MANIFEST = ".pkit/manifest.yaml"
_HUMAN = "human"


def reviewers_gone(tip: TreeState, landing: TreeState) -> Iterator[str]:
    """What the change takes away, as words that finish "This change ..."."""
    before, after = _Reviews(tip), _Reviews(landing)
    if before.mode == _HUMAN != after.mode:
        yield "hands a person's review to agents"
    for name in _only_in(before.registered, after.registered):
        yield f"drops the reviewer `{name}` the project registers"
    for login in _only_in(before.remote, after.remote):
        yield f"drops the reviewer `{login}`, which posts its own verdicts"
    for capability, reviewer in _only_in(after.opted_out, before.opted_out):
        yield f"opts out of the reviewer `{reviewer}` that {capability} requires"
    if before.not_code != after.not_code:
        yield "changes which files count as no code, and so which changes need a reviewer of code"
    yield from _rules_gone(before.rules, after.rules)
    for name, readings in before.readings.items():
        if name in after.readings:
            yield from _readings_gone(name, readings, after.readings[name])


def _only_in(these: Collection[Any], those: Collection[Any]) -> list[Any]:
    """Each of `these` that is not among `those`."""
    return [one for one in dict.fromkeys(these) if one not in those]


@dataclass(frozen=True)
class _Rule:
    """A component's rule that requires a reviewer, `text` the whole of it."""

    capability: str
    reviewer: str
    text: str


def _rules_gone(before: Collection[_Rule], after: Collection[_Rule]) -> Iterator[str]:
    left = list(after)
    gone = []
    for rule in before:
        if rule in left:
            left.remove(rule)
        else:
            gone.append(rule)
    for rule in gone:
        now = next(
            (
                one
                for one in left
                if (one.capability, one.reviewer) == (rule.capability, rule.reviewer)
            ),
            None,
        )
        if now is not None:
            left.remove(now)
        how = "drops" if now is None else "alters"
        yield f"{how} a rule by which {rule.capability} requires the reviewer `{rule.reviewer}`"


def _readings_gone(
    name: str, before: tuple[Focus | None, ...], after: tuple[Focus | None, ...]
) -> Iterator[str]:
    if len(after) < len(before):
        times = "once" if len(after) == 1 else f"{len(after)} times"
        yield f"has the reviewer `{name}` read a change {times} instead of {len(before)} times"
        return
    kept = {focus.name for focus in after if focus}
    for focus in before:
        if focus and focus.name not in kept:
            yield f'drops the reading of the reviewer `{name}` for "{focus.name}"'


class _Reviews:
    """Who reviews a change, and how, as one state of the project says."""

    def __init__(self, state: TreeState) -> None:
        self._state = state
        self._config = dict(state.mapping(project_readings.CONFIG_FILE))

    @property
    def mode(self) -> str:
        return review_mode.resolve_mode(self._config).mode

    @property
    def registered(self) -> list[str]:
        return local_baseline(self._config)

    @property
    def remote(self) -> list[str]:
        return remote_baseline(self._config)

    @cached_property
    def opted_out(self) -> list[tuple[str, str]]:
        found = read_opt_outs(self._config)
        self._refuse(found.errors)
        return [(entry.capability, entry.reviewer) for entry in found.entries]

    @cached_property
    def not_code(self) -> tuple[str, ...]:
        found = required_reviewers.read_not_code(self._config)
        self._refuse(found.errors)
        return found.patterns

    @cached_property
    def _contributed(self) -> list[tuple[str, Any, tuple[ContributionRule, ...]]]:
        """Each registered capability with its declaration, as written and as rules."""
        found = []
        for capability in list_registered_capabilities(dict(self._state.mapping(MANIFEST))):
            path = f".pkit/capabilities/{capability}/{CONTRIBUTIONS_FILENAME}"
            declared = self._state.yaml(path)
            rules, errors = parse_contributions(declared, capability)
            self._refuse(str(error) for error in errors)
            if rules:
                found.append((capability, declared, rules))
        return found

    @cached_property
    def rules(self) -> list[_Rule]:
        return [
            _Rule(capability, str(item["reviewer"]), written(item))
            for capability, declared, _rules in self._contributed
            for item in declared["contributions"]
        ]

    @cached_property
    def readings(self) -> Mapping[str, tuple[Focus | None, ...]]:
        """The focus of each reading of each reviewer the project may require."""
        rules = [rule for _capability, _declared, rules in self._contributed for rule in rules]
        by_name = {rule.reviewer: rule for rule in one_rule_per_reviewer(rules)}
        names = {*self.registered, *by_name}
        agents, refusal = project_readings.agents_of(self._config)
        found = project_readings.read(agents, rules, names)
        self._refuse([refusal] if refusal else [problem.said for problem in found.problems])
        return {
            name: settled_readings.taken(name, found, by_name.get(name)) for name in sorted(names)
        }

    def _refuse(self, problems: Any) -> None:
        said = "; ".join(problems)
        if said:
            raise Unread(f"{said}, at {self._state.name}")
