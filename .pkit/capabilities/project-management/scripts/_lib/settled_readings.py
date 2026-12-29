"""The readings each required reviewer takes, settled for one run of the review
([project-management:DEC-108-project-sets-the-focuses] points 2, 3 and 5).

A reviewer takes a reading for each focus the project lists for it, else as many as the
project's number, else as many as the capability's rule asks for. The project's
settings (`_lib.project_readings`) count as the default branch holds them, so a
change's own list or number does not count in its own review. They are read twice:

- **the change's own copy,** the one in the checkout the review runs in, as the rest of
  the review reads the config. Where it cannot be read, no reviewer runs, so a broken
  list is found in the change that writes it.
- **the default branch's copy,** which counts. A setting there that cannot be read stops
  its reviewer alone, never read as nothing set. So the change that mends it can land
  past that one reviewer, by a person's override. Where the lists as a whole cannot be
  read there, such as `focuses: 5`, nothing says which reviewers they were for. Then
  each reviewer known to have focuses stops, by its capability's rule or by the change's
  own list, and every other one runs as if the project listed none for it.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib import project_readings, waits_key
from _lib.pr_review import local_baseline
from _lib.reading_focuses import Focus, for_each_reading
from _lib.review_contributions import ContributionCollection, ContributionRule
from _lib.review_opt_outs import read_opt_outs

#: What a run does where the default branch's lists as a whole cannot be read.
_LISTS_UNREAD = (
    "Which reviewers it lists focuses for cannot be told, so one that has focuses from its "
    "capability or in this change's own list does not run, and any other runs as if none "
    "were listed for it"
)


@dataclass(frozen=True)
class Settled:
    """The focus of each reading each reviewer takes, None for one with none; and why
    the readings of others cannot be told. `refusal` says why no reviewer may run, a
    line for each reason."""

    taken: Mapping[str, tuple[Focus | None, ...]] = field(default_factory=dict)
    unread: Mapping[str, str] = field(default_factory=dict)
    refusal: tuple[str, ...] = ()
    #: The keys beside the settings that mean nothing, a line for each.
    warnings: tuple[str, ...] = ()


def settle(
    required: Sequence[str],
    contributed: Sequence[ContributionRule],
    installed: ContributionCollection,
    config: Mapping[str, Any],
    capability_root: Path,
) -> Settled:
    """The readings of each of `required`, the reviewers the change requires, by the
    rules it draws, `contributed`. `installed` holds the rules of every installed
    capability, and `config` is the checkout's pm config."""
    registered = {
        *local_baseline(config),
        *(rule.reviewer for rule in read_opt_outs(config).apply(installed).rules),
    }
    own_agents, refusal = project_readings.agents_of(config)
    own = project_readings.read(own_agents, installed.rules, registered)
    if refusal or own.problems:
        return Settled(refusal=(refusal,) if refusal else tuple(one.said for one in own.problems))
    if not required:
        return Settled()

    held = waits_key.held_config(capability_root, project_readings.AGENTS_PATH)
    if held.config is None:
        return Settled(refusal=(held.said,))
    where = f"{project_readings.CONFIG_FILE} (as {held.said} holds it)"
    agents, refusal = project_readings.agents_of(held.config, where)
    project = project_readings.read(agents, installed.rules, {*registered, *required}, where)
    whole = [one for one in project.problems if not one.reviewer]
    if refusal or any(one.path != project_readings.FOCUSES_PATH for one in whole):
        return Settled(refusal=(refusal,) if refusal else tuple(one.said for one in whole))

    rules = {rule.reviewer: rule for rule in contributed}
    with_focuses = {*own.lists, *(name for name, rule in rules.items() if rule.focuses)}
    lists_unread = _why(project.problems, "")
    unread = {
        name: _why(project.problems, name)
        or (lists_unread if name in with_focuses and name not in project.lists else "")
        for name in required
    }
    return Settled(
        taken={
            name: _taken(name, project, rules.get(name)) for name in required if not unread[name]
        },
        unread={name: why for name, why in unread.items() if why},
        warnings=(
            *([f"{lists_unread}. {_LISTS_UNREAD}"] if lists_unread else []),
            *project_readings.unknown_keys(own_agents),
            *(
                line
                for rule in installed.rules
                if rule.reviewer in required
                for line in rule.unknown_said
            ),
        ),
    )


def _why(problems: Collection[project_readings.Problem], reviewer: str) -> str:
    """Why the settings for `reviewer` cannot be read, "" for the whole of them, or ""."""
    return "; ".join(one.said for one in problems if one.reviewer == reviewer)


def _taken(
    reviewer: str, project: project_readings.ProjectReadings, rule: ContributionRule | None
) -> tuple[Focus | None, ...]:
    """The focus of each reading `reviewer` takes: the project's list, else its number,
    else the rule's."""
    if reviewer in project.lists:
        return project.lists[reviewer]
    number = project.numbers.get(reviewer, rule.readings if rule else 1)
    return for_each_reading(rule.focuses if rule else (), number)
