"""What a write of a product's file of links changes in where its elements come from, as the
commands that drop something from it tell it (product-development DEC-020 point 3; DEC-021 point 3):
the element itself, such as one that was partly new and then reads as invented, and each kind that
shows its origin, or shows its general one's again."""

from __future__ import annotations

from _lib.common import ids
from _lib.common.model import Record
from _lib.real_use.origins import origin_lines, origins
from _lib.records.recording import Acted


def told(acted: Acted, links: Record) -> str:
    """What changes, once the file of links of the product of `acted` is `links`, as a question says
    it; nothing where nothing does."""
    root, product = acted.files.root, acted.product
    before, after = (
        origins.of_product(held, product, origins.kept(root, held, product))
        for held in (acted.held, acted.held.with_record(ids.TAKES_AFTER_NAMESPACE, links))
    )
    return origin_lines.then(before, after)
