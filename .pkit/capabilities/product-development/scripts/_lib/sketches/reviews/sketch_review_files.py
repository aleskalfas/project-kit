"""How a fact review is made and kept (product-development DEC-015 points 4, 5 and 7): from what a
judging run came to, or from why none could be made, which the command alone says; in one file
beside its request, with those before it; and, until that request is written, in the agent
workspace, under the name the command that asked for it gives it."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from _lib.common import ids, layout, writes
from _lib.common.writes import Files, Refused
from _lib.research.facts import fact_verdicts
from _lib.research.facts.fact_verdicts import Verdicts
from _lib.sketches.reviews import sketch_reviews as reviews
from _lib.sketches.reviews.sketch_proposal import Proposal
from _lib.sketches.reviews.sketch_readings import Read
from _lib.sketches.reviews.sketch_reviews import Review

_VERSION = 1

#: Where the review of a request not written yet waits, a folder for each product.
WORKSPACE = ".agent-workspace/product-development/fact-reviews"

#: The key by which a file of reviews names its request.
REQUEST = "request"


def made(at: str, proposal: Proposal, read: Read, verdicts: Verdicts) -> Review:
    """The review `verdicts` come to, made at the moment `at` of the words of `proposal`, with those
    of the answers `read` that it rests on."""
    claims = [
        {
            reviews.NUMBER: each.claim.number,
            reviews.PLACE: each.claim.place,
            reviews.WORDS: each.claim.words,
            reviews.VERDICT: each.verdict,
            **({reviews.BECAUSE: each.because} if each.because else {}),
            **({reviews.SAID: [_said(said) for said in each.said]} if each.said else {}),
        }
        for each in verdicts.claims
    ]
    left_out = [
        {
            reviews.NUMBER: number,
            reviews.SAYS: each.says,
            reviews.MISLEADS: each.misleads,
            **({reviews.HOW: each.how} if each.how else {}),
            reviews.ANSWERS: list(each.answers),
        }
        for number, each in enumerate(verdicts.left_out, start=1)
    ]
    named = {n for each in verdicts.claims for said in each.said for n in said.answers}
    named |= {n for each in verdicts.left_out for n in each.answers}
    rested_on = [
        {
            reviews.NUMBER: each.number,
            reviews.ABOUT: read.things[each.thing - 1].name,
            **({reviews.QUESTION: each.question} if each.question else {}),
            reviews.SAYS: each.answer.says,
            reviews.PASSAGE: each.answer.passage,
            reviews.QUOTE: each.answer.quote,
            **({reviews.MODEL: each.answer.model} if each.answer.model else {}),
            reviews.SOURCE: read.sources.get(each.answer.passage, each.answer.passage),
            **({reviews.ADDRESSES_AN_AI: True} if each.addresses_an_ai else {}),
        }
        for each in read.answers
        if each.number in named
    ]
    return Review(
        {
            reviews.AT: at,
            reviews.JUDGED: proposal.fingerprint().as_data(),
            reviews.PASSAGES: {
                reviews.KEPT: read.passages,
                reviews.READ: read.passages_read,
                **({reviews.NOT_GIVEN: read.not_given} if read.not_given else {}),
            },
            reviews.CLAIMS: claims,
            reviews.LEFT_OUT: left_out,
            reviews.ANSWERS: rested_on,
        }
    )


def _said(said: fact_verdicts.Said) -> dict[str, Any]:
    return {
        reviews.VERDICT: said.verdict,
        **({reviews.ANSWERS: list(said.answers)} if said.answers else {}),
        **({reviews.WHY: said.why} if said.why else {}),
    }


def none_made(at: str, proposal: Proposal, why: str, words: str) -> Review:
    """That no review could be made at the moment `at` of the words of `proposal`: `why`, by its
    name, and in the command's own words."""
    fingerprint = proposal.fingerprint().as_data()
    not_reviewed = {reviews.WHY: why, reviews.WORDS: words}
    return Review({reviews.AT: at, reviews.JUDGED: fingerprint, reviews.NOT_REVIEWED: not_reviewed})


# --- beside the request ---------------------------------------------------------------------------


def put(files: Files, request_id: str, request_rel: str, held: Sequence[Review]) -> str:
    """Put into `files` the reviews `held` of the request `request_id`, whose file is `request_rel`,
    in the file beside it, and return where that lies."""
    rel = layout.fact_review_path(request_rel)
    files.put(
        rel,
        {
            "pkit_schema": layout.FACT_REVIEW,
            "schema_version": _VERSION,
            REQUEST: ids.reference(ids.SKETCH_REQUEST_NAMESPACE, request_id),
            reviews.REVIEWS: [dict(each.data) for each in held],
        },
    )
    return rel


# --- waiting for its request ----------------------------------------------------------------------


def lies_at(product: str, name: str) -> str:
    """Where the review of a request of `product` not written yet waits under `name`, relative to
    the project root."""
    return f"{WORKSPACE}/{product}/{name}.json"


def keep_waiting(root: Path, product: str, name: str, review: Review) -> None:
    """Have `review` wait under `name`, in the place of an earlier one."""
    path = root / lies_at(product, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"version": _VERSION, "review": review.data}, ensure_ascii=False, indent=1)
    writes.write_whole(path, text.encode("utf-8"))


def waiting(root: Path, product: str, name: str) -> Review | None:
    """The review that waits under `name`, None where there is none. Raises Refused for one that
    cannot be read."""
    rel = lies_at(product, name)
    try:
        data = json.loads((root / rel).read_text(encoding="utf-8"))
        if data["version"] != _VERSION or not isinstance(data["review"], dict):
            raise ValueError("a version this command does not know")
    except FileNotFoundError:
        return None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise Refused(
            f"`{rel}`, which holds the review of this request's words, cannot be read: {exc}. Have "
            f"them judged again"
        ) from exc
    return Review(data["review"])
