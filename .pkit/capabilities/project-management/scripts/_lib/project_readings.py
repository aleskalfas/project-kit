"""What the project's pm config says of its reviewers' readings: how many times one
reads each change, or what each of its readings looks for first
([project-management:DEC-106-readings-of-one-reviewer] point 1,
[project-management:DEC-108-project-sets-the-focuses] points 1, 2 and 5):

    review:
      agents:
        readings:
          docs-reviewer: 2
        focuses:
          code-reviewer:
            - what the task says
            - name: wrong numbers
              text: Check units, rounding and missing data.

Either is for any reviewer the local path starts, a baseline one among them, and wins
over its capability's. A reviewer takes a number or a list, never both. What cannot be
read is a problem naming the file and the reviewer, never read as nothing set. A
setting for a reviewer the local path does not start applies to nothing: a plain name
in its list is not looked up, and `pre-check` reports it.

Pure: `_lib.settled_readings` reads the config's copies.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import known_keys, reading_focuses, reading_numbers
from _lib.reading_focuses import FOCUSES_KEY, Focus
from _lib.review_contributions import ContributionRule

AGENTS_PATH = "review.agents"
READINGS_KEY = "readings"
READINGS_PATH = f"{AGENTS_PATH}.{READINGS_KEY}"
FOCUSES_PATH = f"{AGENTS_PATH}.{FOCUSES_KEY}"
CONFIG_FILE = ".pkit/capabilities/project-management/project/config.yaml"


@dataclass(frozen=True)
class Problem:
    """Why the setting at `path` cannot be read for `reviewer`, "" for the whole of it."""

    path: str
    said: str
    reviewer: str = ""


@dataclass(frozen=True)
class ProjectReadings:
    """The project's numbers and lists by reviewer, and why others cannot be read. No
    reviewer with a problem has a number or a list."""

    numbers: Mapping[str, int]
    lists: Mapping[str, tuple[Focus, ...]]
    problems: tuple[Problem, ...] = ()

    def unregistered(self, registered: Collection[str]) -> tuple[tuple[str, str], ...]:
        """Each setting for a reviewer that is none of `registered`: its path and the
        reviewer, in the order named."""
        named = [(READINGS_PATH, one) for one in self.numbers]
        named += [(FOCUSES_PATH, one) for one in self.lists]
        return tuple((path, reviewer) for path, reviewer in named if reviewer not in registered)


def agents_of(config: Any, where: str = CONFIG_FILE) -> tuple[Mapping[str, Any], str]:
    """The `review.agents` block of a whole pm config, empty where there is none, and
    why it cannot be read, or ""."""
    block = config
    for path, key in (("review", "review"), (AGENTS_PATH, "agents")):
        block = block.get(key) if isinstance(block, Mapping) else None
        if block is None:
            return {}, ""
        if not isinstance(block, Mapping):
            return {}, f"`{path}` in {where} must be a mapping, got {block!r}"
    return block, ""


def read(
    agents: Mapping[str, Any],
    rules: Sequence[ContributionRule],
    registered: Collection[str],
    where: str = CONFIG_FILE,
) -> ProjectReadings:
    """The settings in `agents`, a `review.agents` block of the config `where` names.
    `rules` are those of every installed capability, whose focuses a plain name is
    looked up among, and `registered` the reviewers the local path starts."""
    named, problems = _by_reviewer(
        agents.get(READINGS_KEY), READINGS_PATH, reading_numbers.EXPECTED, where
    )
    listed, more = _by_reviewer(agents.get(FOCUSES_KEY), FOCUSES_PATH, "a list of focuses", where)
    problems += more

    numbers = {name: reading_numbers.whole_number(raw) for name, raw in named.items()}
    problems += [
        Problem(
            READINGS_PATH,
            f"`{READINGS_PATH}` in {where}: the number for reviewer `{name}` must be "
            f"{reading_numbers.EXPECTED}, got {named[name]!r}",
            name,
        )
        for name, number in numbers.items()
        if number is None
    ]

    lists: dict[str, tuple[Focus, ...]] = {}
    for name, raw in listed.items():
        shipped = (
            reading_focuses.texts_by_name(rule.focuses for rule in rules if rule.reviewer == name)
            if name in registered
            else None
        )
        lists[name], said = reading_focuses.parse_project(raw, shipped)
        if name in named:
            said.append(f"stands beside a number under `{READINGS_PATH}`: set one or the other")
        problems += [
            Problem(
                FOCUSES_PATH,
                f"`{FOCUSES_PATH}` in {where}: the list for reviewer `{name}` {one}",
                name,
            )
            for one in said
        ]

    unread = {problem.reviewer for problem in problems}
    return ProjectReadings(
        {name: number for name, number in numbers.items() if number and name not in unread},
        {name: focuses for name, focuses in lists.items() if name not in unread},
        tuple(problems),
    )


def _by_reviewer(
    raw: Any, path: str, holds: str, where: str
) -> tuple[dict[str, Any], list[Problem]]:
    """The setting `raw` at `path` by reviewer, where it maps each to what it `holds`."""
    if raw is None:
        return {}, []
    if not isinstance(raw, Mapping):
        said = f"`{path}` in {where} must map each reviewer to {holds}, got {raw!r}"
        return {}, [Problem(path, said)]
    problems = [
        Problem(path, f"`{path}` in {where} names a reviewer that is not a name: {name!r}")
        for name in raw
        if not _is_name(name)
    ]
    return {name: value for name, value in raw.items() if _is_name(name)}, problems


def _is_name(name: Any) -> bool:
    return isinstance(name, str) and bool(name.strip())


def unknown_keys(agents: Mapping[str, Any], where: str = CONFIG_FILE) -> tuple[str, ...]:
    """A line for each key of the `review.agents` block `agents` that means nothing
    there, such as a misspelt `focusses`."""
    return tuple(
        f"`{AGENTS_PATH}.{key}` in {where} is no setting of `{AGENTS_PATH}`, so it does nothing"
        for key in known_keys.unknown(agents, "config.schema.json", "review", "agents")
    )
