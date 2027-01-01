"""Where the fact reviews of a sketch request are kept (product-development DEC-015 points 5 to 7):
in one file beside the request, those of its words and those of the pictures drawn for it, each the
latest last; and, until that request is written, in the agent workspace, under the name the command
that asked for it gives it."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from _lib.common import ids, layout
from _lib.common.reading import as_mapping
from _lib.common.writes import Files
from _lib.research.facts import fact_waiting
from _lib.sketches.reviews import sketch_picture_reviews
from _lib.sketches.reviews import sketch_reviews as reviews
from _lib.sketches.reviews.sketch_picture_reviews import PictureReview
from _lib.sketches.reviews.sketch_reviews import Review

_VERSION = 1

#: Where the review of a request not written yet waits, a folder for each product.
WORKSPACE = ".agent-workspace/product-development/fact-reviews"

#: The key by which a file of reviews names its request.
REQUEST = "request"


# --- beside the request ---------------------------------------------------------------------------


def put(files: Files, request_id: str, request_rel: str, held: Sequence[Review]) -> str:
    """Put into `files` the reviews `held` of the request `request_id`, whose file is `request_rel`,
    in the file beside it, and return where that lies. What the file keeps of the pictures drawn
    for it stays."""
    rel = layout.fact_review_path(request_rel)
    files.put(
        rel,
        {
            **as_mapping(files.value(rel)),
            "pkit_schema": layout.FACT_REVIEW,
            "schema_version": _VERSION,
            REQUEST: ids.reference(ids.SKETCH_REQUEST_NAMESPACE, request_id),
            reviews.REVIEWS: [dict(each.data) for each in held],
        },
    )
    return rel


def put_pictures(files: Files, request_rel: str, held: Sequence[PictureReview]) -> str:
    """Put into `files` the reviews `held` of the pictures drawn for the request whose file is
    `request_rel`, in the file beside it that holds the reviews of its words, and return where that
    lies."""
    rel = layout.fact_review_path(request_rel)
    kept = [dict(each.data) for each in held]
    files.put(rel, {**as_mapping(files.value(rel)), sketch_picture_reviews.PICTURES: kept})
    return rel


# --- waiting for its request ----------------------------------------------------------------------


def lies_at(product: str, name: str) -> str:
    """Where the review of a request of `product` not written yet waits under `name`, relative to
    the project root."""
    return f"{WORKSPACE}/{product}/{name}.json"


def keep_waiting(root: Path, product: str, name: str, review: Review) -> None:
    """Have `review` wait under `name`, in the place of an earlier one."""
    fact_waiting.keep(root, lies_at(product, name), review.data)


def waiting(root: Path, product: str, name: str) -> Review | None:
    """The review that waits under `name`, None where there is none. Raises Refused for one that
    cannot be read."""
    held = fact_waiting.read(root, lies_at(product, name), "this request's words")
    return Review(held) if held is not None else None
