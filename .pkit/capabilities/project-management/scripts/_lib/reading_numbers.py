"""How many times each required reviewer reads a change
([project-management:DEC-106-readings-of-one-reviewer] point 1).

A rule of a capability's reviewer contribution may name a number, its *readings*, 1
where it names none (`_lib.review_contributions` reads it through `whole_number`).
The project may name its own for any local reviewer, a baseline one among them, in
its pm config:

    review:
      agents:
        readings:
          code-reviewer: 1

The project's number wins, whether it is higher or lower. A number that cannot be
read is an error naming the file and the reviewer, never read as 1. A number for a
reviewer nothing registers applies to nothing, and `pre-check` reports it.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

#: The key under `review.agents` in the project's pm config, and the path every
#: message names.
READINGS_KEY = "readings"
READINGS_PATH = f"review.agents.{READINGS_KEY}"
CONFIG_FILE = ".pkit/capabilities/project-management/project/config.yaml"

#: What a number must be, in a message.
EXPECTED = "a whole number of 1 or more"


def whole_number(raw: Any) -> int | None:
    """`raw` as a number of readings, or None where it is none."""
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        return None
    return raw


@dataclass(frozen=True)
class ProjectNumbers:
    """The numbers the project's config names, by reviewer, or why they cannot be
    read; with an error, no number is returned."""

    numbers: Mapping[str, int] = field(default_factory=dict)
    errors: tuple[str, ...] = ()

    def unregistered(self, registered: Collection[str]) -> tuple[str, ...]:
        """The reviewers named that are none of `registered`, in the order named."""
        return tuple(name for name in self.numbers if name not in registered)

    def for_each(self, reviewers: Iterable[str], contributed: Mapping[str, int]) -> dict[str, int]:
        """How many times each of `reviewers` reads the change: the project's number,
        else the one `contributed` gives, else once."""
        return {name: self.numbers.get(name, contributed.get(name, 1)) for name in reviewers}


def read_project_numbers(config: Any) -> ProjectNumbers:
    """The numbers in the project's whole pm config."""
    review = config.get("review") if isinstance(config, Mapping) else None
    agents = review.get("agents") if isinstance(review, Mapping) else None
    return parse_project_numbers(agents.get(READINGS_KEY) if isinstance(agents, Mapping) else None)


def parse_project_numbers(raw: Any) -> ProjectNumbers:
    """The numbers in `raw`, the value under `review.agents.readings`."""
    if raw is None:
        return ProjectNumbers()
    where = f"`{READINGS_PATH}` in {CONFIG_FILE}"
    if not isinstance(raw, Mapping):
        return ProjectNumbers(
            errors=(f"{where} must map each reviewer to {EXPECTED}, got {raw!r}",)
        )
    errors: list[str] = []
    numbers: dict[str, int] = {}
    for reviewer, value in raw.items():
        number = whole_number(value)
        if not isinstance(reviewer, str) or not reviewer.strip():
            errors.append(f"{where} names a reviewer that is not a name: {reviewer!r}")
        elif number is None:
            errors.append(
                f"{where}: the number for reviewer `{reviewer}` must be {EXPECTED}, got {value!r}"
            )
        else:
            numbers[reviewer] = number
    return ProjectNumbers(errors=tuple(errors)) if errors else ProjectNumbers(numbers)
