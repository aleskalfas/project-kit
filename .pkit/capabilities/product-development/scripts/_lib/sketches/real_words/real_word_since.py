"""What the research model says of a real thing otherwise than it did when a sketch request brought
its lines (product-development DEC-020 point 5; DEC-007 point 5). No sketcher is started once a line
no longer stands as it was given (`real_word_standing`): the person withdraws the request and asks
again. Of a sketch drawn already, the page and the status say what changed, and nothing is asked. A
new line that would come by itself is told too, and so is what a review since names against a line.
Neither holds back a start."""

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
from _lib.sketches.real_words import real_word_file, real_word_offers, real_word_standing
from _lib.sketches.real_words.real_word import Offers
from _lib.sketches.real_words.real_word_file import Kept
from _lib.sketches.real_words.real_word_offers import Research
from _lib.sketches.real_words.real_word_standing import quoted
from _lib.sketches.requests import sketch_drawable
from _lib.sketches.requests import sketch_requests as requests


@dataclass(frozen=True)
class Since:
    """What of a real thing the research model says otherwise than a request brought: each line it
    `lost`, in prose, with why; each it `gained`, which nobody dropped; and what is now
    `said_against` a line that stands."""

    lost: tuple[str, ...]
    gained: tuple[str, ...]
    said_against: tuple[str, ...] = ()

    @property
    def said(self) -> str:
        """It in one sentence, without its stop."""
        gained = [f"it says now {each}" for each in self.gained]
        return "; ".join([*self.lost, *self.said_against, *gained])


def of_request(research: Research, held: Holdings, request: Mapping[str, Any]) -> dict[int, Since]:
    """Of each real thing `request` brought lines of, by its element's number, what `research` says
    otherwise now; one of which it says the same left out."""
    field = research.field
    every = real_word_file.of_request(held, request)
    drawn = {each.thing for each in every.values()}
    found: dict[int, Since] = {}
    for number, of in every.items():
        meant = field.models.of(of.models)
        offers = research.of(of.thing, meant)
        known = {real_word_standing.name_of(each, field) for each in (*of.lines, *of.dropped)}
        lost: list[str] = []
        against: dict[str, str] = {}
        for each in of.lines:
            among = real_word_standing.offering(research, each, meant, offers)
            why = real_word_standing.lost(each, among, field)
            if why is None:
                against |= _against(each, among, field)
            else:
                lost.append(why)
        since = Since(
            lost=tuple(lost),
            gained=tuple(
                quoted(each.words)
                for each in offers.by_itself(drawn)
                if each.name not in known and each.name not in against
            ),
            said_against=tuple(against.values()),
        )
        if since != Since((), ()):
            found[number] = since
    return found


def named(
    held: Holdings, request: Mapping[str, Any], since: Mapping[int, Since]
) -> tuple[str, ...]:
    """The name of each real thing `since` tells of, as `request` kept it."""
    every = real_word_file.of_request(held, request)
    return tuple(dict.fromkeys(one_line(every[number].name) for number in since))


def _against(kept: Kept, offers: Offers, field: Field) -> dict[str, str]:
    """Each line of `offers` that a review names against the line `kept`, which stands there, and
    did not when that was let through: by its name, in prose, with the words of both. So too where
    one that says the same is contested since."""
    line = offers.named(real_word_standing.name_of(kept, field))
    same = (
        {line.name: f"another statement that says {quoted(kept.says)} is contested now"}
        if line is not None and line.also_contested and not kept.also_contested
        else {}
    )
    return same | {
        other.name: f"sources disagree now on {quoted(kept.says)}: {quoted(other.words)}"
        for other in (offers.against(line) if line is not None else ())
        if other.said.words not in kept.disagrees_with
    }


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
