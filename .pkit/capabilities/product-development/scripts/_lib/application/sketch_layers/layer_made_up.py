"""What a sketcher said it made up, by the thing it made it up of (product-development DEC-018
point 5): told when it handed the drawing back, and kept with it. A view that an earlier version
drew, or that the person kept, has its words there, so a guess used again is still told as one."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping
from _lib.sketches import sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.saving import sketch_folder


def of_sketch(held: Holdings, product: str, data: Mapping[str, Any]) -> dict[int, list[str]]:
    """What was made up of each element the latest version of the sketch `data` of `product` draws,
    by its number, each once. What was made up of a view is of the element the view draws."""
    kept = kept_views.of_product(held, product)
    drawn = [as_mapping(each.get(sketches.VIEWS)) for each in reversed(sketches.versions(data))]
    found: dict[int, list[str]] = {}
    for part in sketches.parts(sketches.latest(data)):
        if part.view is None or part.element is None:
            continue
        sources = [*(each.get(part.view) for each in drawn)]
        if part.view in kept:
            sources.append(kept[part.view].data)
        words = next((as_mapping(each) for each in sources if each is not None), {})
        its = found.setdefault(part.element, [])
        details = map(one_line, map(str, as_list(words.get(sketch_folder.UNDESCRIBED))))
        its += [each for each in details if each not in its]
    return {element: each for element, each in found.items() if each}
