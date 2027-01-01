"""How the review of a finished drawing's pictures is told (product-development DEC-015 points 6 and
7): how many were looked at, what was found, what misleads first, each with what it goes against,
and what nobody looked at; or *pictures not reviewed*, and why. `show`, the status, the command that
judges them and the sketch explorer all tell it from here. A sketch of an idea, one whose request
was written before anyone was asked, and a request nothing was drawn for have none, and nothing is
said of them."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count
from _lib.research.facts import fact_quote_lines
from _lib.sketches import sketches
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.reviews import sketch_picture_reviews, sketch_review_lines
from _lib.sketches.reviews.sketch_picture_reviews import PictureReview

_NOT_REVIEWED = "pictures not reviewed"


def summary(review: PictureReview) -> str:
    """What `review` came to, in a line."""
    why = review.not_reviewed
    if why is not None:
        return f"{_NOT_REVIEWED}: {why}"
    kinds = Counter(each.said for each in review.found)
    said = [f"{count(review.seen, 'picture', 'pictures')} looked at"]
    said += [f"{many} {kind}" for kind, many in kinds.items()] or ["nothing found"]
    return "; ".join(said)


def review_lines(review: PictureReview, indent: str = "") -> list[str]:
    """What `review` says: what it came to, each thing found, and what it did not take in."""
    lines = [f"{indent}{summary(review)}"]
    for each in review.found:
        lines.append(f"{indent}  {each.told}")
        lines += fact_quote_lines.of(each.quotes, f"{indent}    ")
    lines += [f"{indent}  not looked at: {each}" for each in review.not_seen]
    return [*lines, *sketch_review_lines.not_taken_in(review.data, f"{indent}  ")]


# --- a drawing, and a product's sketches ----------------------------------------------------------


def request_lines(root: Path, held: Holdings, product: str, data: Mapping[str, Any]) -> list[str]:
    """The lines `show` gives what was found in the pictures drawn for the request `data` of
    `product`, in the project at `root`; none for one of nothing real, or nothing was drawn for."""
    made = sketches.made_from(held, product, str(data.get("id")))
    if made is None or requests.shows(data) != requests.HOW_IT_WAS:
        return []
    came = sketch_picture_reviews.of_drawing(root, held, *made)
    if isinstance(came, str):
        return [f"  {_NOT_REVIEWED}: {came}{_how_to(*made, data)}"]
    if came.not_reviewed is not None:
        return review_lines(came, "  ")
    at = came.data.get("at", "")
    return [f"  what was found in its pictures, {at}:", *review_lines(came, "    ")]


def _how_to(sketch: Record, version: Mapping[str, Any], data: Mapping[str, Any]) -> str:
    """The command that has the pictures of `version` of `sketch`, drawn for the request `data`,
    judged; empty for an earlier version, whose pictures nobody has judged any more."""
    latest = sketches.latest(sketch.data).get(requests.NUMBER) == version.get(requests.NUMBER)
    return f": `pkit product sketch judge {sketch.data.get('id')}`" if latest else ""


def unreviewed_lines(root: Path, held: Holdings, product: str, indent: str) -> list[str]:
    """The lines that list the sketches of `product` whose latest version shows how something real
    was and whose pictures were not reviewed, each with why; none where each was."""
    lines = []
    for sketch_id, record in sketches.of_product(held, product).items():
        version = sketches.latest(record.data)
        request = sketches.request_of(held, version)
        if request is None or requests.shows(request.data) != requests.HOW_IT_WAS:
            continue
        came = sketch_picture_reviews.of_drawing(root, held, record, version)
        why = came if isinstance(came, str) else came.not_reviewed
        if why is not None:
            lines.append(f"{indent}  {sketch_id}  {why}")
    head = f"{indent}sketches of how something real was, {_NOT_REVIEWED}:"
    return [head, *lines] if lines else []


def document(
    root: Path, held: Holdings, sketch: Record, version: Mapping[str, Any]
) -> dict[str, Any] | None:
    """What the sketch explorer shows of the review of the pictures of `version` of `sketch`: what
    it came to, each thing found, as `sketch_review_lines.document` gives a finding, and what nobody
    looked at; None for one that does not show how something real was."""
    request = sketches.request_of(held, version)
    if request is None or requests.shows(request.data) != requests.HOW_IT_WAS:
        return None
    came = sketch_picture_reviews.of_drawing(root, held, sketch, version)
    if isinstance(came, str):
        return {"said": f"{_NOT_REVIEWED}: {came}", "findings": [], "not_seen": []}
    return {
        "said": summary(came),
        "findings": [
            {
                "said": f"{each.where}: {each.said}",
                "words": each.words,
                "why": each.why,
                "quotes": sketch_review_lines.quotes_shown(each.quotes),
                "despite": None,
            }
            for each in came.found
        ],
        "not_seen": came.not_seen,
    }
