"""Where a draft of a field place lies between being shown and the person's yes
(product-development DEC-012 point 3): one for each place, so a place's many statements are handed
over once. How a draft is kept and held to what was shown is `drafts`', and what it would write over
the files as they stand is `field_place_drafted`'s."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from _lib.common import ids
from _lib.common.writes import Refused
from _lib.real_use import drafts
from _lib.real_use.drafts import Kept
from _lib.real_use.places import field_place_document, field_places

#: The command that shows a draft of a place.
COMMAND = "pkit product place draft"


def lies_at(place_id: str) -> str:
    """Where the draft of the field place `place_id` lies, relative to the project. Raises Refused
    for an id of another form, so no path is built from anything else."""
    named = ids.named(place_id)
    if named is None or named.kind != ids.FIELD_PLACE_NAMESPACE:
        raise Refused(
            f"`{place_id}` is no field place's id, such as `cafe--fp-001-baristas-side`, which "
            f"`{COMMAND}` prints"
        )
    return f"{field_places.WORKSPACE}/{place_id}.json"


def keep(root: Path, place_id: str, document: str, shown: Sequence[str]) -> None:
    """Keep the draft `document` of the place `place_id`, of which the lines `shown` were shown, in
    place of an earlier one."""
    drafts.keep(root, lies_at(place_id), document, shown)


def waits(root: Path, place_id: str) -> bool:
    """Whether a draft of the place `place_id` waits. Raises Refused as `lies_at` does."""
    return (root / lies_at(place_id)).is_file()


def read(root: Path, place_id: str) -> Kept:
    """The draft kept of the place `place_id`. Raises Refused where none is, or it cannot be
    read."""
    return drafts.read(root, lies_at(place_id), place_id, COMMAND)


def remove(root: Path, place_id: str) -> None:
    """Remove the draft of the place `place_id`, where one waits."""
    drafts.remove(root, lies_at(place_id))


def named(root: Path, product: str) -> list[tuple[str, str]]:
    """The id of each place of `product` a draft of which waits, with the name the draft gives it.
    One that cannot be read, or gives none, is left out: whoever asks for it is told why."""
    found = []
    for path in sorted((root / field_places.WORKSPACE).glob("*.json")):
        its = ids.named(path.stem)
        if its is None or its.kind != ids.FIELD_PLACE_NAMESPACE or its.product != product:
            continue
        try:
            name = field_place_document.read(read(root, path.stem).document).name
        except Refused:
            continue
        if name is not None:
            found.append((path.stem, name))
    return found
