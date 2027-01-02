"""What the commands that write a sketch request, and the one that records a start on it, ask of its
fact review (product-development DEC-015 point 5): a request of how something real was is written,
and a sketcher started on it, only with a review of its words as they stand, or with why none could
be made, which only a judging the command ran says. A claim left contradicted, and something left
out that would mislead, take the person's why. The words of a request not written yet are judged by
the command that writes it, given `--judge`, and the review waits under that request's name until
then, for `--findings` to tell in full. A request of an idea, and one written before anyone was
asked, is asked for nothing."""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common.model import Holdings, Record
from _lib.common.writes import Files, Refused
from _lib.real_use.places import field_places
from _lib.records import acting
from _lib.records.acting import Context
from _lib.records.shaping import shaping_writes
from _lib.research.facts import fact_limits, fact_reviews, fact_whys
from _lib.sketches.requests.sketch_element_words import ElementWords
from _lib.sketches.reviews import (
    sketch_judging,
    sketch_proposal,
    sketch_review_files,
    sketch_review_lines,
    sketch_reviews,
)
from _lib.sketches.reviews.sketch_proposal import Proposal
from _lib.sketches.reviews.sketch_reviews import Review

#: The flags that have the words judged, and that tell all the review found, each writing nothing,
#: the one that has what was judged already judged once more, and the one that gives the person's
#: why.
JUDGE = "--judge"
FINDINGS = "--findings"
AGAIN = "--again"
DESPITE = "--despite"


def flags(parser: argparse.ArgumentParser) -> None:
    """Add the flags that have the words of the request judged, or tell all their review found, in
    place of writing it, and the one that answers what it found, as it is written: one of them."""
    either = parser.add_mutually_exclusive_group()
    either.add_argument(
        JUDGE,
        action="store_true",
        help="For how it was: write nothing, and have an agent hold these very words against what "
        "was read by `research read-passages`, on your yes to what that may cost. It prints what "
        "it found, the worst first, a line each with the quotes it rests on. Of words judged "
        "already it prints that again, and starts nothing. Then give the same command without it: "
        "a request of how it was is written only with this review. "
        f"{fact_limits.time_told(fact_limits.read().judging)}",
    )
    either.add_argument(
        FINDINGS,
        action="store_true",
        help="For how it was, once these words were judged: write nothing and start nothing, and "
        "print all the review found, with what the words leave out that misleads nobody, which "
        f"`{JUDGE}` only counts.",
    )
    despite_flag(either)
    again_flag(parser, f"With `{JUDGE}`: have")


def again_flag(parser: argparse.ArgumentParser, opens: str = "Have") -> None:
    """Add the flag that has what a review stands of judged once more, whose help `opens` so."""
    parser.add_argument(
        AGAIN,
        action="store_true",
        help=f"{opens} what was judged already judged once more, such as once research quoted "
        "more. It costs what the first judging did.",
    )


def refuse_again_alone(args: argparse.Namespace) -> None:
    """Raise Refused where `args` asks for a judging once more, and for no judging."""
    if args.again and not args.judge:
        raise Refused(f"`{AGAIN}` has words judged once more: give it with `{JUDGE}`")


def despite_flag(parser: argparse._ActionsContainer) -> None:
    """Add the flag that gives the person's why for going on against a finding."""
    parser.add_argument(
        DESPITE,
        action="append",
        nargs=2,
        default=[],
        metavar=("FINDING", "TEXT"),
        help="Why the sketch is drawn against a finding of its review that says a claim is "
        "contradicted, or that what is left out would mislead, by the finding's name, such as "
        "`claim-4` or `left-out-1`, in your words; give it once for each.",
    )


def proposal_of(
    root: Path,
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    words: Mapping[int, ElementWords] | None = None,
) -> Proposal | None:
    """The proposal of the request `data` of `product`, None where it does not show how it was.
    `words` are those each real element would have in a request not written yet, by its number."""
    read_by = field_places.around(root, held, product)
    return sketch_proposal.of(held, product, data, read_by, words)


# --- a request not written yet --------------------------------------------------------------------


def waits_as(slug: str, redraws: str | None = None) -> str:
    """The name the review of a request not written yet waits under: its `slug`, after the sketch it
    `redraws`, where it does."""
    return f"{redraws}--{slug}" if redraws is not None else slug


def judge(
    ctx: Context,
    held: Holdings,
    product: str,
    content: Mapping[str, Any],
    name: str,
    words: Mapping[int, ElementWords],
    *,
    decided: bool,
    again: bool,
) -> int:
    """Have the words of the request `content`, not written yet, whose real elements would have
    `words`, judged, given what an earlier
    review of them under `name` found, and keep the review there. Where that is of these very words,
    it starts nothing, unless they are to be judged `again`. Says what was found, and returns the
    command's exit code. Raises Refused for one that does not show how it was."""
    proposal = proposal_of(ctx.root, held, product, content, words)
    if proposal is None:
        raise Refused(f"only a sketch of how something real was is judged: leave `{JUDGE}` out")
    listed_by = f"the same command with `{FINDINGS}` lists them"
    before = sketch_review_files.waiting(ctx.root, product, name)
    if before is not None and not again and stands(before, proposal):
        ctx.say(NOT_AGAIN)
        say(ctx, before, listed_by=listed_by)
        return acting.DONE
    review = sketch_judging.judged(ctx, held, product, proposal, before, decided=decided)
    if review.not_reviewed is not None and before is not None and stands(before, proposal):
        ctx.say(f"{sketch_review_lines.summary(review)}. The earlier review of these words stands.")
        return acting.REFUSED
    sketch_review_files.keep_waiting(ctx.root, product, name, review)
    say(ctx, review, listed_by=listed_by)
    or_else = (
        "with this review, or mend the words and have them judged again"
        if review.not_reviewed is None
        else "all the same, which then says so, or try again once that is mended"
    )
    ctx.say(
        f"Nothing of the project changed. Give the same command without `{JUDGE}` to write the "
        f"request {or_else}."
    )
    return code_of(review)


def tell(
    ctx: Context,
    held: Holdings,
    product: str,
    content: Mapping[str, Any],
    name: str,
    words: Mapping[int, ElementWords],
) -> int:
    """Tell all that the review waiting under `name` found of the words of the request `content`,
    not written yet, whose real elements would have `words`, and whether they changed since. Raises
    Refused where none waits."""
    proposal = proposal_of(ctx.root, held, product, content, words)
    if proposal is None:
        raise Refused(f"only a sketch of how something real was is judged: leave `{FINDINGS}` out")
    review = _waiting(ctx, product, name)
    for line in sketch_review_lines.review_lines(review):
        ctx.say(line)
    if not review.judged(proposal):
        ctx.say(f"The words changed since: `{JUDGE}` has them judged as they stand.")
    return acting.DONE


def _waiting(ctx: Context, product: str, name: str) -> Review:
    """The review that waits under `name`. Raises Refused where none does."""
    review = sketch_review_files.waiting(ctx.root, product, name)
    if review is None:
        raise Refused(
            f"a sketch of how something real was is written only once its words were held against "
            f"what research found: give the same command with `{JUDGE}` first"
        )
    return review


#: What a command says where a review stands of the very words it was to have judged.
NOT_AGAIN = (
    f"These very words were judged already, so nothing was started and nothing paid. `{AGAIN}` has "
    f"them judged once more."
)


def stands(review: Review, proposal: Proposal) -> bool:
    """Whether `review` was made, and of these very words."""
    return review.not_reviewed is None and review.judged(proposal)


def say(ctx: Context, review: Review, *, listed_by: str) -> None:
    """Say what `review` found, and which findings take the person's why. What misleads nobody is
    counted, with the command that lists it, `listed_by`."""
    for line in sketch_review_lines.review_lines(review, listed_by=listed_by):
        ctx.say(line)
    if review.unanswered:
        ctx.say(f"To have it drawn all the same, give your why for each: {_flags(review)}")


def code_of(review: Review) -> int:
    """The exit code of a command that had words judged: other than done where none could be."""
    return acting.DONE if review.not_reviewed is None else acting.REFUSED


@dataclass(frozen=True)
class Taken:
    """The review a request is written with, and the name it waited under."""

    review: Review
    product: str
    name: str

    @property
    def asked(self) -> list[str]:
        """What the question that takes the person's yes says of it."""
        said = [sketch_review_lines.summary(self.review)]
        said += [
            f"drawn against {each.name}, “{each.words}”, since {each.despite}"
            for each in self.review.findings
            if each.despite is not None
        ]
        return said


def taken(
    ctx: Context,
    held: Holdings,
    product: str,
    content: Mapping[str, Any],
    name: str,
    words: Mapping[int, ElementWords],
    despite: Sequence[Sequence[str]],
) -> Taken | None:
    """The review the request `content`, whose real elements have `words`, is written with, the one
    that waits under `name`, with the person's whys, `despite`; None where it shows no real thing.
    Raises Refused where no review waits, where its words are others, where a finding that takes a
    why has none, and as `_whys` does."""
    proposal = proposal_of(ctx.root, held, product, content, words)
    if proposal is None:
        _none_given(despite)
        return None
    review = _waiting(ctx, product, name)
    if not review.judged(proposal):
        raise Refused(
            f"the words changed since they were judged: have them judged again, by the same "
            f"command with `{JUDGE}`"
        )
    answered = _answered(ctx, review, despite)
    return Taken(answered, product, name)


def put(files: Files, request: Record, review: Taken | None) -> None:
    """Put into `files` the review the new request `request` is written with, beside it, and take
    away the one that waited; nothing where it has none."""
    if review is None:
        return
    sketch_review_files.put(files, str(request.data["id"]), request.rel, [review.review])
    files.take_away(sketch_review_files.lies_at(review.product, review.name))


# --- a request a sketcher is started on -----------------------------------------------------------


def for_start(
    ctx: Context,
    files: Files,
    held: Holdings,
    product: str,
    request: Record,
    despite: Sequence[Sequence[str]],
) -> None:
    """Refuse a start on the request `request` of `product` where it shows how it was and holds no
    review, or not of its words as they stand, or one with a finding that takes the person's why
    and has none. Puts the whys given, `despite`, into its latest review."""
    proposal = proposal_of(ctx.root, held, product, request.data)
    if proposal is None:
        _none_given(despite)
        return
    request_id = str(request.data["id"])
    again = f"`pkit product sketch request judge {request_id}`"
    every = sketch_reviews.of_request(held, request_id)
    if not every:
        raise Refused(
            f"the sketch request `{request_id}` shows how something real was, and its words were "
            f"never held against what research found: have them judged, {again}"
        )
    if not every[-1].judged(proposal):
        raise Refused(
            f"the words of the sketch request `{request_id}` changed since they were judged, so "
            f"what would be drawn is not what was judged: have them judged again, {again}"
        )
    answered = _answered(ctx, every[-1], despite)
    if despite:
        sketch_review_files.put(files, request_id, request.rel, [*every[:-1], answered])


# --- the person's whys ----------------------------------------------------------------------------


def _answered(ctx: Context, review: Review, despite: Sequence[Sequence[str]]) -> Review:
    """`review` with the person's whys, `despite`. Raises Refused for one given twice, with no
    words, or against a finding that asks for none or that it does not hold, and where one that asks
    is left without."""
    asking = {each.name for each in review.findings if each.needs_a_why}
    whys = {
        name: shaping_writes.stamped(ctx, {fact_reviews.WHY: why})
        for name, why in fact_whys.given(DESPITE, despite, asking).items()
    }
    answered = review.with_whys(whys) if whys else review
    if left := answered.unanswered:
        found = "; ".join(f"{each.name}, {each.said}: “{each.words}”" for each in left)
        raise Refused(
            f"what research found goes against this sketch: {found}. Mend the words and have them "
            f"judged again, or say why it is drawn all the same: {_flags(answered)}"
        )
    return answered


def _flags(review: Review) -> str:
    return " ".join(f'{DESPITE} {each.name} "<why>"' for each in review.unanswered)


def _none_given(despite: Sequence[Sequence[str]]) -> None:
    if despite:
        raise Refused(
            f"only a sketch of how something real was has a review: leave `{DESPITE}` out"
        )
