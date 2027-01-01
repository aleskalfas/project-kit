"""The limits the reading of a product's passages, and the judging of a proposal by it, are held to,
read from `limits.yaml`, their one place (DEC-015 points 3, 4 and 8)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from _lib import backbone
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
class PlaceJudgingLimits:
    """What `limits.yaml` holds for the runs that judge a field place: their times, as for the
    `judging`, and how many go at once; what one costs at most, in US cents, and how large a part of
    what all cost a yes adds for a second look; how many bytes one is given, and how many statements
    and marks it judges, though one thing is never split; and how much it says is left out, at the
    most."""

    call: float
    seconds: int
    least_seconds: int
    ending: int
    late: int
    at_once: int
    cents: float
    share_again: float
    file_bytes: int
    statements: int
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
    time it is waited for, how many go at once and what one costs at most, in US cents: before its
    file, for a thousand tokens of that and for its answer, and how many bytes a token has at the
    least; how many bytes a file of passages holds, and one of those read again, in how many files
    what one held is read again, how large a part of what reading each once costs a yes adds for
    that, and for how many files its sum is worked out; how many real things one call takes, and the
    most characters of a name, of a purpose and of what a thing is; the most characters
    of what an answer says, the fewest words of a quote and the most answers of a run; and what
    holds for the `judging`, for that of a field place, `place_judging`, and for the judging of
    `pictures`."""

    call: float
    seconds: int
    least_seconds: int
    ending: int
    late: int
    at_once: int
    cents_before: float
    cents_a_thousand_tokens: float
    cents_answer: float
    bytes_a_token: float
    file_bytes: int
    file_bytes_again: int
    split_again: int
    share_again: float
    files: int
    things: int
    name: int
    purpose: int
    what: int
    says: int
    quote_words: int
    answers: int
    judging: JudgingLimits
    place_judging: PlaceJudgingLimits
    pictures: PictureLimits

    @property
    def runs_a_call(self) -> int:
        """How many runs one call starts at the least, where each takes its whole time."""
        return self.at_once * max(1, int(self.call // (self.seconds + self.ending)))

    def cents_of(self, size: int) -> float:
        """What a run on a file of `size` bytes costs at most, in US cents."""
        tokens = size / self.bytes_a_token
        return self.cents_before + self.cents_a_thousand_tokens * tokens / 1000 + self.cents_answer

    def bytes_after(self, size: int) -> int:
        """How many bytes a file holds at most of what one of `size` bytes held, once that was too
        much for its run."""
        return min(self.file_bytes_again, size // self.split_again)


#: The limits of a command that judges in one call.
OneCall = JudgingLimits | PlaceJudgingLimits | PictureLimits


def minutes(limits: OneCall) -> int:
    """How many minutes a command that judges in one call may take, the stop of a run that is slow
    to end among them, so that whoever runs it gives it as long."""
    return math.ceil((limits.call + limits.late + backbone.STOPPING) / 60)


def time_told(limits: OneCall) -> str:
    """How the help of a command that judges in one call says how long it may take."""
    return (
        f"It may take up to {minutes(limits)} minutes, longer than a harness may give a command "
        f"nobody watches: give it that long, or a run that was paid for is lost."
    )


def read() -> FactLimits:
    """The limits as the capability ships them."""
    data = as_mapping(read_yaml(LIMITS))
    run, answer = as_mapping(data["run"]), as_mapping(data["answer"])
    cents = as_mapping(run["cents"])
    judging, pictures = as_mapping(data["judging"]), as_mapping(data["pictures"])
    place = as_mapping(data["place-judging"])
    return FactLimits(
        call=float(data["call-seconds"]),
        seconds=int(run["seconds"]),
        least_seconds=int(run["least-seconds"]),
        ending=int(run["ending-seconds"]),
        late=int(run["late-seconds"]),
        at_once=int(run["at-once"]),
        cents_before=float(cents["before"]),
        cents_a_thousand_tokens=float(cents["a-thousand-tokens"]),
        cents_answer=float(cents["answer"]),
        bytes_a_token=float(run["bytes-a-token"]),
        file_bytes=int(data["file-bytes"]),
        file_bytes_again=int(data["file-bytes-again"]),
        split_again=int(data["split-again"]),
        share_again=float(data["share-again"]),
        files=int(data["files"]),
        things=int(data["things"]),
        name=int(data["name"]),
        purpose=int(data["purpose"]),
        what=int(data["what"]),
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
        place_judging=PlaceJudgingLimits(
            call=float(place["call-seconds"]),
            seconds=int(place["seconds"]),
            least_seconds=int(place["least-seconds"]),
            ending=int(place["ending-seconds"]),
            late=int(place["late-seconds"]),
            at_once=int(place["at-once"]),
            cents=float(place["cents"]),
            share_again=float(place["share-again"]),
            file_bytes=int(place["file-bytes"]),
            statements=int(place["statements"]),
            left_out=int(place["left-out"]),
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
