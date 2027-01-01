"""What a storyboard's request says frame by frame, as the person gives it (product-development
DEC-007 point 5): in each frame, told by its number, what happens, and the state of each element
that matters there, in their words. A request that draws a storyboard again starts from what the
request before it said, as it starts from that one's annotations, with the frames given anew in
place of theirs and those dropped left out. Each refusal is made here, when it is written. Whether
the page has the frame is the check's (`sketch_note_checks`)."""

from __future__ import annotations

import argparse
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from typing import Any

from _lib.common.model import Holdings
from _lib.common.writes import Refused
from _lib.records.shaping.shaping_writes import quoted
from _lib.records.words import words_of
from _lib.sketches.requests import sketch_drawable, sketch_request_writes
from _lib.sketches.requests import sketch_requests as requests

FLAG = "--frame"
DROP_FLAG = "--drop-frame"

Frame = Mapping[str, Any]


def flag(parser: argparse.ArgumentParser) -> None:
    """Add the flag that says what happens in a frame."""
    parser.add_argument(
        FLAG,
        action="append",
        nargs="+",
        default=[],
        metavar=("NUMBER", "TEXT"),
        help="For a storyboard, a frame by its number, from 1, then what happens in it, in your "
        "words, then, for each element whose state matters there, its id and its state, such as "
        "`3 'The thumb lifts' cafe--el-002-ready-lamp 'lights half a second later'`; give it once "
        "for each frame. The check of its page has time for about six frames of four things with "
        "three states each: past that, ask for fewer.",
    )


def drop_flag(parser: argparse.ArgumentParser) -> None:
    """Add the flag that leaves out what the request before said of a frame."""
    parser.add_argument(
        DROP_FLAG,
        nargs="+",
        type=int,
        default=[],
        metavar="NUMBER",
        help="Each frame, by its number, of which the request says nothing any longer.",
    )


def content(
    held: Holdings,
    product: str,
    given: Sequence[Sequence[str]],
    brought: Collection[str],
    *,
    storyboard: bool,
    before: Iterable[Frame] = (),
    dropped: Collection[int] = (),
) -> dict[str, Any]:
    """What a request of `product` keeps of its frames, in their order: those of `before`, the
    request it comes after, but the ones `dropped`, then those `given`, each its number, what
    happens and, by twos, an element and its state, in place of what `before` says of the same
    frame. Raises Refused for a sketch that is no storyboard, one dropped that `before` does not
    hold, one given twice or both dropped and given, and what `_read` and `_shows` refuse."""
    if (given or dropped) and not storyboard:
        raise Refused(f"only a storyboard has frames: leave `{FLAG if given else DROP_FLAG}` out")
    kept = {each[requests.NUMBER]: dict(each) for each in before}
    for number in dict.fromkeys(dropped):
        if number not in kept:
            listed = ", ".join(map(str, kept)) or "none"
            raise Refused(
                f"the request before this one says nothing of a frame {number} to drop: it tells "
                f"of {listed}"
            )
        del kept[number]
    read = [_read(held, product, *each) for each in given]
    anew = {each[requests.NUMBER]: each for each in read}
    for number in anew:
        if sum(each[requests.NUMBER] == number for each in read) > 1:
            raise Refused(f"frame {number} is given twice to `{FLAG}`: say in one what happens")
        if number in dropped:
            raise Refused(f"frame {number} is both dropped and told anew: do one")
    kept |= anew
    for frame in kept.values():
        _shows(held, frame, brought)
    return {requests.FRAMES: [kept[number] for number in sorted(kept)]} if kept else {}


def _read(
    held: Holdings, product: str, number: str, happens: str = "", *states: str
) -> dict[str, Any]:
    """A frame as `FLAG` gives it. Raises Refused for a number that is none from 1, no words, an
    element with no state or given twice, and one the product does not hold or that is retired."""
    if not (number.isascii() and number.isdigit() and int(number) > 0):
        raise Refused(f"`{FLAG}` begins with a frame's number, from 1, and `{number}` is none")
    words = words_of(FLAG, happens)
    if len(states) % 2:
        raise Refused(
            f"frame {number} gives `{states[-1]}` no state: after what happens come an element's "
            f"id and its state, by twos"
        )
    told: list[dict[str, Any]] = []
    for element_id, state in zip(states[::2], states[1::2], strict=True):
        if not state.strip():
            raise Refused(f"frame {number} names `{element_id}` with no state: say how it stands")
        named = sketch_request_writes.in_tree(held, product, requests.STANDS_IN, [element_id])
        if any(named.items() <= each.items() for each in told):
            raise Refused(f"frame {number} names `{element_id}` twice: say its state in one")
        told.append({**named, requests.WORDS: state.strip()})
    return {
        requests.NUMBER: int(number),
        requests.WORDS: words,
        **({requests.ELEMENT_STATES: told} if told else {}),
    }


def _shows(held: Holdings, frame: Frame, brought: Collection[str]) -> None:
    """Refuse a frame, given or brought from the request before, that names an element that is not
    among `brought`, those the request brings."""
    for each in requests.element_states(frame):
        for element_id in requests.STANDS_IN.ids(each):
            gone = sketch_drawable.not_brought(held, element_id, brought)
            if gone is not None:
                number = frame[requests.NUMBER]
                raise Refused(
                    f"frame {number} says the state of `{element_id}`, which {gone}: have it drawn "
                    f"too, `--elements`, or say frame {number} without it, `{FLAG}`"
                )


def asked(data: Mapping[str, Any]) -> Iterator[str]:
    """What the request `data` says of each frame, as a question lists it."""
    for frame in requests.frames(data):
        states = "".join(
            f", {requests.STANDS_IN.said(each)} {quoted(each[requests.WORDS])}"
            for each in requests.element_states(frame)
        )
        yield f"frame {frame[requests.NUMBER]}, {quoted(frame[requests.WORDS])}{states}"
