"""How long an agent run may last: the bounds the run command holds a run to, which also
say how old a folder a run made must be before no run can still be using it."""

from __future__ import annotations

#: The time the runner keeps, past the run's limit, to end the harness and
#: answer. The backbone stops the runner only once this too has passed.
RUNNER_MARGIN_SECONDS = 30

#: The longest limit a run takes: a week. It keeps every wait on the run well
#: inside what the operating system's timers take.
MAX_LIMIT_SECONDS = 7 * 24 * 60 * 60
