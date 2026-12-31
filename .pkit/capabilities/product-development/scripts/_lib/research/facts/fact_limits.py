"""The limits the reading of a product's passages, and the judging of a proposal by it, are held to,
read from `limits.yaml`, their one place (DEC-015 points 3, 4 and 8)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _lib.common.reading import as_mapping, read_yaml

LIMITS = Path(__file__).with_name("limits.yaml")


@dataclass(frozen=True)
class JudgingLimits:
    """What `limits.yaml` holds for the one run that judges a proposal: how long its `call` has; how
    long the run has, the least it is started with, how much of the call's time is kept for its
    ending, how long past the call's time it is waited for, and what it costs at most, in US cents;
    how many bytes of answers it is given; and how many verdicts it gives on one claim, and how much
    it says is left out, at the most."""

    call: float
    seconds: int
    least_seconds: int
    ending: int
    late: int
    cents: float
    answers_bytes: int
    verdicts_a_claim: int
    left_out: int


@dataclass(frozen=True)
class PictureLimits:
    """What `limits.yaml` holds for the one run that judges the pictures of a finished drawing: its
    times, as for the `judging`; what it costs at most, in US cents, and how much each picture adds;
    how many pictures it is given; how many bytes of answers; and how much it says is wrong, at the
    most."""

    call: float
    seconds: int
    least_seconds: int
    ending: int
    late: int
    cents: float
    cents_a_picture: float
    pictures: int
    answers_bytes: int
    faults: int


@dataclass(frozen=True)
class FactLimits:
    """What `limits.yaml` holds: how long one `call` has; of one run, how long it has, the least it
    is started with, how much of the call's time is kept for its ending, how long past the call's
    time it is waited for, how many go at once and what one costs at most, in US cents; how many
    bytes a file of passages holds, and one of those read again, and how many files one yes covers;
    how many real things one call takes, and the most characters of a name and of a purpose; the
    most characters of what an answer says, the fewest words of a quote and the most answers of a
    run; and what holds for the `judging` and for the judging of `pictures`."""

    call: float
    seconds: int
    least_seconds: int
    ending: int
    late: int
    at_once: int
    cents: float
    file_bytes: int
    file_bytes_again: int
    files: int
    things: int
    name: int
    purpose: int
    says: int
    quote_words: int
    answers: int
    judging: JudgingLimits
    pictures: PictureLimits

    @property
    def runs_a_call(self) -> int:
        """How many runs one call starts at the least, where each takes its whole time."""
        return self.at_once * max(1, int(self.call // (self.seconds + self.ending)))


def read() -> FactLimits:
    """The limits as the capability ships them."""
    data = as_mapping(read_yaml(LIMITS))
    run, answer = as_mapping(data["run"]), as_mapping(data["answer"])
    judging, pictures = as_mapping(data["judging"]), as_mapping(data["pictures"])
    return FactLimits(
        call=float(data["call-seconds"]),
        seconds=int(run["seconds"]),
        least_seconds=int(run["least-seconds"]),
        ending=int(run["ending-seconds"]),
        late=int(run["late-seconds"]),
        at_once=int(run["at-once"]),
        cents=float(run["cents"]),
        file_bytes=int(data["file-bytes"]),
        file_bytes_again=int(data["file-bytes-again"]),
        files=int(data["files"]),
        things=int(data["things"]),
        name=int(data["name"]),
        purpose=int(data["purpose"]),
        says=int(answer["says"]),
        quote_words=int(answer["quote-words"]),
        answers=int(answer["answers"]),
        judging=JudgingLimits(
            call=float(judging["call-seconds"]),
            seconds=int(judging["seconds"]),
            least_seconds=int(judging["least-seconds"]),
            ending=int(judging["ending-seconds"]),
            late=int(judging["late-seconds"]),
            cents=float(judging["cents"]),
            answers_bytes=int(judging["answers-bytes"]),
            verdicts_a_claim=int(judging["verdicts-a-claim"]),
            left_out=int(judging["left-out"]),
        ),
        pictures=PictureLimits(
            call=float(pictures["call-seconds"]),
            seconds=int(pictures["seconds"]),
            least_seconds=int(pictures["least-seconds"]),
            ending=int(pictures["ending-seconds"]),
            late=int(pictures["late-seconds"]),
            cents=float(pictures["cents"]),
            cents_a_picture=float(pictures["cents-a-picture"]),
            pictures=int(pictures["pictures"]),
            answers_bytes=int(pictures["answers-bytes"]),
            faults=int(pictures["faults"]),
        ),
    )
