"""What the reviews of a finished drawing's pictures say (product-development DEC-015 points 6 and
7). They are kept beside the request the drawing was made for, under its reviews of the words, and
the latest counts. Each keeps the digest of the page it judged. A sketch drawn again fulfils another
request, whose file is its own, and a page that was changed by hand has another digest, so what was
said of one drawing is never said of another. `fact_picture_reviews` makes a review and reads it."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping
from _lib.research.facts import fact_picture_reviews, fact_reviews
from _lib.research.facts.fact_picture_reviews import Found
from _lib.sketches import sketches
from _lib.sketches.saving import sketch_saved

#: The key a request's file of reviews holds them under.
PICTURES = "pictures"

#: Why a drawing has no review of its pictures, where the project keeps none of it.
NEVER_ASKED = "nobody had them looked at yet"
ANOTHER_DRAWING = "its page changed since they were looked at"


@dataclass(frozen=True)
class PictureReview:
    """One review of a drawing's pictures, as its file holds it."""

    data: Mapping[str, Any]

    @property
    def not_reviewed(self) -> str | None:
        """Why the pictures could not be reviewed, in the command's words; None where they were."""
        return fact_reviews.why_none(self.data)

    @property
    def seen(self) -> int:
        """How many pictures the run looked at."""
        return len(as_list(self.data.get(fact_picture_reviews.SEEN)))

    @property
    def not_seen(self) -> list[str]:
        """Each part of the drawing nobody looked at, with why."""
        return [
            one_line(str(each)) for each in as_list(self.data.get(fact_picture_reviews.NOT_SEEN))
        ]

    @property
    def found(self) -> list[Found]:
        """What is wrong with the pictures, what misleads first."""
        return fact_picture_reviews.found(self.data)

    def judged(self, drawing: str) -> bool:
        """Whether it is of the drawing whose digest is `drawing`."""
        return self.data.get(fact_picture_reviews.DRAWING) == drawing


def digest(text: str) -> str:
    """What tells the drawing of the saved page `text` from every other."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def of_request(held: Holdings, request_id: str) -> list[PictureReview]:
    """The reviews of the pictures drawn for the request `request_id`, the latest last."""
    record = held.fact_reviews.get(request_id)
    entries = as_list(record.data.get(PICTURES)) if record is not None else []
    return [PictureReview(as_mapping(each)) for each in entries]


def of_drawing(
    root: Path, held: Holdings, sketch: Record, version: Mapping[str, Any]
) -> PictureReview | str:
    """The review of the pictures of `version` of `sketch`, in the project at `root`, that counts,
    or why there is none of this very drawing."""
    named = next(iter(sketches.FULFILS.ids(version)), "")
    every = of_request(held, named)
    if not every:
        return NEVER_ASKED
    try:
        text = sketch_saved.text(root, sketch_saved.page_of(root, sketch, version))
    except (OSError, UnicodeDecodeError):
        return "its page cannot be read, so nothing tells whether they are of it"
    return every[-1] if every[-1].judged(digest(text)) else ANOTHER_DRAWING
