"""The limits the reading of a product's passages is held to, read from `limits.yaml`, their one
place (DEC-015 points 3 and 8)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _lib.common.reading import as_mapping, read_yaml

LIMITS = Path(__file__).with_name("limits.yaml")


@dataclass(frozen=True)
class FactLimits:
    """What `limits.yaml` holds: how long one `call` has; of one run, how long it has, the least it
    is started with, how much of the call's time is kept for its ending, how long past the call's
    time it is waited for, how many go at once and what one costs at most, in US cents; how many
    bytes a file of passages holds, and how many files one yes covers; how many real things one call
    takes, and the most characters of a name and of a purpose; and the most characters of what an
    answer says, the fewest words of a quote and the most answers of a run."""

    call: float
    seconds: int
    least_seconds: int
    ending: int
    late: int
    at_once: int
    cents: float
    file_bytes: int
    files: int
    things: int
    name: int
    purpose: int
    says: int
    quote_words: int
    answers: int


def read() -> FactLimits:
    """The limits as the capability ships them."""
    data = as_mapping(read_yaml(LIMITS))
    run, answer = as_mapping(data["run"]), as_mapping(data["answer"])
    return FactLimits(
        call=float(data["call-seconds"]),
        seconds=int(run["seconds"]),
        least_seconds=int(run["least-seconds"]),
        ending=int(run["ending-seconds"]),
        late=int(run["late-seconds"]),
        at_once=int(run["at-once"]),
        cents=float(run["cents"]),
        file_bytes=int(data["file-bytes"]),
        files=int(data["files"]),
        things=int(data["things"]),
        name=int(data["name"]),
        purpose=int(data["purpose"]),
        says=int(answer["says"]),
        quote_words=int(answer["quote-words"]),
        answers=int(answer["answers"]),
    )
