"""What a test's product keeps of its field, for a sketch of how something was: one field place,
written by the command that writes one, whose used things are the real things such a sketch shows
(product-development DEC-020 point 5)."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence

from tests.product_development_world import DECIDED, World, ok, set_up_once

#: The parts of a used thing as a test gives them: each with its statements, and the one source that
#: says them all.
Parts = Mapping[str, Sequence[str]]

SLUG = "as-it-was"


def real(product: str, number: int) -> str:
    """The id of the used thing `number` of the place `with_real_things` writes for `product`."""
    return f"{product}--fp-001-{SLUG}--ut-{number:03d}"


@set_up_once
def with_real_things(here: World, product: str, source: str, things: Mapping[str, Parts]) -> None:
    """Write the place for `product`, with `things` by their names, in their order, each statement
    from the passage `source`, which the product's evidence file holds."""
    draft = {
        "name": "As it was",
        "used-things": [
            {
                "name": name,
                **{
                    part: [{"words": words, "sources": [source]} for words in said]
                    for part, said in parts.items()
                },
            }
            for name, parts in things.items()
        ],
    }
    ok(here, "place_draft", product, "--slug", SLUG, given=json.dumps(draft))
    ok(here, "place_write", "--unreviewed", f"{product}--fp-001-{SLUG}", DECIDED)
