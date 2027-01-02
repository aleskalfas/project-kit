"""What the research model says of a real thing otherwise than it did when a sketch request brought
its lines (product-development DEC-020 point 5; DEC-007 point 5). No sketcher is started once a line
was changed, taken away or contested, or rests on a passage that a reading says addresses an AI: the
person withdraws the request and asks again. Of a sketch drawn already, the page and the status say
what changed, a new line that would come by itself among it, and nothing is asked."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use.takes_after.field_said import Field
from _lib.sketches.real_words import real_word_file, real_word_offers, real_word_settling
from _lib.sketches.real_words.real_word import Offers
from _lib.sketches.real_words.real_word_file import Kept
from _lib.sketches.real_words.real_word_offers import Research
from _lib.sketches.requests import sketch_drawable
from _lib.sketches.requests import sketch_requests as requests


@dataclass(frozen=True)
class Since:
    """What of a real thing the research model says otherwise than a request brought: each line it
    `lost`, in prose, with why; and each it `gained`, which nobody dropped."""

    lost: tuple[str, ...]
    gained: tuple[str, ...]

    @property
    def said(self) -> str:
        """It in one sentence, without its stop."""
        gained = [f"it says now {each}" for each in self.gained]
        return "; ".join([*self.lost, *gained])


def of_request(research: Research, held: Holdings, request: Mapping[str, Any]) -> dict[int, Since]:
    """Of each real thing `request` brought lines of, by its element's number, what `research` says
    otherwise now; one of which it says the same left out."""
    field = research.field
    every = real_word_file.of_request(held, request)
    drawn = {each.thing for each in every.values()}
    found: dict[int, Since] = {}
    for number, of in every.items():
        offers = research.of(of.thing, field.models.of(of.models))
        known = {real_word_settling.name_of(each, field) for each in (*of.lines, *of.dropped)}
        since = Since(
            lost=tuple(why for each in of.lines if (why := _lost(each, offers, field)) is not None),
            gained=tuple(
                f"“{one_line(each.words)}”"
                for each in offers.by_itself(drawn)
                if each.name not in known
            ),
        )
        if since.lost or since.gained:
            found[number] = since
    return found


def named(
    held: Holdings, request: Mapping[str, Any], since: Mapping[int, Since]
) -> tuple[str, ...]:
    """The name of each real thing `since` tells of, as `request` kept it."""
    every = real_word_file.of_request(held, request)
    return tuple(dict.fromkeys(one_line(every[number].name) for number in since))


def _lost(kept: Kept, offers: Offers, field: Field) -> str | None:
    """Why the line `kept` may be given no longer, None where it may. Another name of a level or a
    piece changes nothing."""
    said, name = f"“{one_line(kept.says)}”", real_word_settling.name_of(kept, field)
    if name in offers.held_back:
        return f"{said} rests on a passage that a reading says addresses an AI"
    why = next((why for each, why in offers.barred if each.name == name), None)
    if why is not None:
        return f"{said} may be brought no longer, since {why}"
    line = offers.named(name)
    if line is None or bool(line.level) != bool(kept.level):
        return f"{said} is said there no longer"
    if line.contested and not kept.contested:
        return f"{said} is contested now"
    return None


# --- a start --------------------------------------------------------------------------------------


def still_given(root: Path, held: Holdings, product: str, request: Record) -> None:
    """Refuse a start on `request` of `product`, of how something was, where a real thing in it has
    no line of the research model, as in one written before they came, or where one it brings may be
    given no longer."""
    real = requests.real(request.data)
    if not real:
        return
    request_id = str(request.data["id"])
    again = sketch_drawable.withdraw_and_ask_again(request_id, request.data, product)
    kept = real_word_file.of_request(held, request.data)
    without = [
        element_id
        for entry in real
        for element_id in requests.IS_REAL.ids(entry)
        if (read := ids.read_numbered(element_id)) is None or read.number not in kept
    ]
    if without:
        listed = ", ".join(f"`{each}`" for each in without)
        raise Refused(
            f"the sketch request `{request_id}` brings nothing the research model says of what "
            f"{listed} shows, and a sketch of how it was is drawn from that alone. {again}"
        )
    research = real_word_offers.of_product(root, held, product)
    lost = [
        f"of {one_line(kept[number].name)}, {each}"
        for number, since in of_request(research, held, request.data).items()
        for each in since.lost
    ]
    if lost:
        raise Refused(
            f"what the sketch request `{request_id}` brings of the research model no longer stands "
            f"as you let it through: {'; '.join(lost)}. {again}"
        )
