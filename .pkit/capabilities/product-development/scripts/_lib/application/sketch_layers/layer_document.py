"""All that the page of a sketch with its layers shows, as plain values (product-development
DEC-018): each thing the sketch draws, with its words, and what stands beside it, a signal in a
sketch of how something real was and an origin in one of an idea; each frame; what is said of the
sketch as a whole; and what its evidence opens with. The page only draws it. It is worked out each
time from the sketch's files, and nothing is written."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any

from _lib.application.sketch_layers import (
    layer_acts,
    layer_captions,
    layer_made_up,
    layer_sentences,
    layer_since,
    layer_statements,
)
from _lib.application.sketch_layers.layer_acts import Acts
from _lib.application.sketch_layers.layer_origins import LeftOut, Origin, Origins
from _lib.application.sketch_layers.layer_since import Gone, Went
from _lib.application.sketch_layers.layer_statements import Backed, Placed, Signal, Statement
from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count, joined
from _lib.common.plain_text import capital, one_line
from _lib.common.reading import as_text
from _lib.common.writes import Refused
from _lib.records import kinds
from _lib.records.elements import element_values, elements
from _lib.records.shaping import shaping
from _lib.research.facts import fact_passages, fact_reviews
from _lib.research.facts.fact_findings import Quote
from _lib.research.facts.fact_passages import Passage
from _lib.sketches import sketch_marks, sketch_versions, sketches
from _lib.sketches.real_words import real_word_file, real_word_offers, real_word_since
from _lib.sketches.real_words.real_word_file import KeptOf
from _lib.sketches.real_words.real_word_since import Since
from _lib.sketches.requests import sketch_element_words
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.requests.sketch_element_words import ElementWords
from _lib.sketches.reviews import sketch_picture_reviews, sketch_review_lines, sketch_reviews
from _lib.sketches.reviews.sketch_reviews import Review
from _lib.sketches.sketch_marks import Marks

#: What the section opens with wherever it has quotes, and where some are held back.
_READ_BY_A_TOOL = "A tool read the quotes. Nobody compared them with their pages."
_HELD_BACK = (
    "Some passages address an AI. They are held back here, and so is each reason that rests on "
    "them: {} in all."
)


class Rests(Enum):
    """What the third layer shows that a thing rests on: the evidence for something real, or the
    origin of a thing of the product."""

    EVIDENCE = "evidence"
    ORIGIN = "origin"


@dataclass(frozen=True)
class Thing:
    """An element the sketch draws: its `number` and name; what it is for and how it works, as the
    sketch was drawn from them; the person's `notes`; the `states` it can be shown in; the `frames`
    that draw it, None among them for a drawing with none; what is `said` of it, and whether that
    was `reviewed`; what was `made_up`; whether it `is_an_idea` in a sketch of something real;
    whether its words `changed` since; its `origin`, None for one that has none to tell; what it
    `acts` on and is acted on by, in a sketch of an idea; whether it stands `inside`
    another; `whose` words these are, where it takes them over from an element it is a kind of;
    and, of a real thing whose words came from the research model, the lines the person `dropped`,
    and what research says otherwise `since`, empty where it says the same. `gone` says that it was
    retired, or moved among the elements, None where neither is so."""

    number: int
    name: str
    purpose: str
    how: str
    notes: tuple[str, ...]
    states: tuple[str, ...]
    frames: tuple[int | None, ...]
    said: tuple[tuple[int | None, Statement], ...]
    reviewed: bool
    made_up: tuple[str, ...]
    is_an_idea: bool
    changed: bool
    origin: Origin | None
    acts: Acts
    inside: bool
    whose: str = ""
    dropped: tuple[str, ...] = ()
    since: str = ""
    gone: Gone | None = None

    @property
    def key(self) -> str:
        """How the drawing names it, such as `el-004`."""
        return ids.drawn_number(self.number)

    @property
    def has_a_box(self) -> bool:
        """Whether it has a box: one inside another only where something is said of it."""
        words = (self.purpose, self.how, self.notes, self.said, self.made_up)
        acts = (self.acts.on, self.acts.by)
        return not self.inside or any((*words, *acts))

    def said_in(self, frame: int | None) -> tuple[Statement, ...]:
        """What is said of it in general, and there in `frame`."""
        return tuple(each for at, each in self.said if at is None or at == frame)

    def signal(self, frame: int | None) -> Signal | None:
        """The signal of its box in `frame`; None for a thing that has none."""
        if self.origin is not None or self.is_an_idea:
            return None
        return layer_statements.signal(self.said_in(frame), reviewed=self.reviewed)

    @property
    def overall(self) -> Signal | None:
        """The signal of it whatever the frame, by all that is said of it; None for a thing that has
        none."""
        if self.origin is not None or self.is_an_idea:
            return None
        return layer_statements.signal(self.everything, reviewed=self.reviewed)

    @property
    def to_look_at_in(self) -> tuple[int | None, ...]:
        """The frames in which its box says to look."""
        signals = ((frame, self.signal(frame)) for frame in self.frames)
        return tuple(at for at, signal in signals if signal is not None and signal.look)

    @property
    def everything(self) -> tuple[Statement, ...]:
        """All that is said of it, wherever."""
        return tuple(each for _, each in self.said)


@dataclass(frozen=True)
class Frame:
    """A frame of a storyboard: its `number`, its `caption` as drawn, what is `said` of it, by the
    words its request has for it, and whether that was `reviewed`. `reworded` says that the caption
    is in other words than those, which no review judged."""

    number: int
    caption: str
    said: tuple[Statement, ...]
    reviewed: bool
    reworded: bool = False

    @property
    def key(self) -> str:
        """How the page names it."""
        return f"frame-{self.number}"

    @property
    def signal(self) -> Signal | None:
        """The signal at its caption; None where nothing is said of it. Of what is said, a caption
        in other words has no bars, and says to look where that does."""
        of_the_words = layer_statements.signal(self.said, reviewed=self.reviewed)
        if self.reworded:
            return Signal(Backed.NOT_CHECKED, of_the_words.look)
        return of_the_words if self.said else None


@dataclass(frozen=True)
class SeenInPictures:
    """What the review of the finished pictures found: where, what, why, its quotes, and how many
    were held back."""

    where: str
    found: str
    words: str
    why: str
    quotes: tuple[Quote, ...]
    held_back: int


@dataclass(frozen=True)
class Document:
    """A sketch with its layers: its id, its `title` as drawn, its question, what it `rests` on,
    whether its words were `reviewed`, its `frames` and `things`, what is `said` of it as a whole,
    what the review of its `pictures` found, what its product has `left_out` on purpose of real
    things, for a sketch of an idea, and what the section under the drawing `opens` with, each a
    sentence."""

    sketch: str
    title: str
    question: str
    rests: Rests
    reviewed: bool
    frames: tuple[Frame, ...]
    things: tuple[Thing, ...]
    said: tuple[Statement, ...]
    pictures: tuple[SeenInPictures, ...]
    left_out: tuple[LeftOut, ...]
    opens: tuple[str, ...]

    @property
    def signal(self) -> Signal | None:
        """The sign beside the title: that something in the sketch is in doubt, or that it had no
        review; None where neither is so."""
        if self.rests is Rests.ORIGIN:
            return None
        if not self.reviewed:
            return Signal(Backed.NOT_CHECKED, look=False)
        said = (*self.said, *(s for each in (*self.frames, *self.things) for s in _all(each)))
        return Signal(None, look=True) if any(each.doubtful for each in said) else None


def _all(of: Frame | Thing) -> tuple[Statement, ...]:
    return of.said if isinstance(of, Frame) else of.everything


def of(root: Path, held: Holdings, product: str, sketch: Record, marked: Marks) -> Document:
    """What the page of `sketch`, one of `product` in the project at `root`, shows of its latest
    version, whose saved page is `marked`."""
    return _Reading(root, held, product, sketch, marked).document()


class _Reading:
    """A sketch's latest version as its files hold it, read once."""

    def __init__(
        self, root: Path, held: Holdings, product: str, sketch: Record, marked: Marks
    ) -> None:
        self._root, self._held, self._product = root, held, product
        self._sketch, self._marked = sketch, marked
        self._version = sketches.latest(sketch.data)
        request = sketches.request_of(held, self._version)
        self._request: Mapping[str, Any] = request.data if request is not None else {}
        self._shows = requests.shows(self._request)
        saved = shaping.moment(self._version.get(shaping.AT))
        self._start = requests.start_before(self._request, saved) if saved is not None else {}
        self._drawn_from = sketch_element_words.brought(self._start)
        self._origins = Origins(
            root,
            held,
            product,
            self._passages(),
            str(self._request.get("id")),
            shaping.moment(self._start.get(shaping.AT)) or saved,
        )
        self._notes = sketch_versions.standing_notes(held, sketch.data)
        self._frames = tuple(
            number
            for each in marked.frames
            if (number := sketch_marks.number(each.get(sketch_marks.FRAME))) is not None
        )

    def document(self) -> Document:
        rests = Rests.ORIGIN if self._shows == requests.AN_IDEA else Rests.EVIDENCE
        review = self._review() if self._shows == requests.HOW_IT_WAS else None
        reviewed = review is not None and review.not_reviewed is None
        placed = self._placed(review) if rests is Rests.EVIDENCE else []
        things = tuple(self._things(rests, placed, reviewed=reviewed))
        drawn = {each.number for each in things}
        frames = tuple(self._framed(rests, placed, drawn, reviewed=reviewed))
        standing = {id(each) for of in (*things, *frames) for each in _all(of)}
        question = sketch_versions.purpose_of(self._held, self._sketch.data)
        question = one_line(as_text(question.get(requests.QUESTION)) or "")
        whole = tuple(each for _, each in placed if id(each) not in standing)
        pictures = self._pictures() if self._shows == requests.HOW_IT_WAS else ()
        every = {id(each): each for _, each in placed}.values()
        real = [
            each.statement
            for thing in things
            if thing.origin is not None
            for after in thing.origin.after
            for each in after.said
        ]
        held_back = sum(each.held_back for each in (*every, *real, *pictures))
        return Document(
            sketch=str(self._sketch.data["id"]),
            title=self._title() or question,
            question=question,
            rests=rests,
            reviewed=reviewed,
            frames=frames,
            things=things,
            said=whole,
            pictures=pictures,
            left_out=self._origins.all_left_out() if rests is Rests.ORIGIN else (),
            opens=tuple(self._opens(rests, review, things, held_back)),
        )

    def _title(self) -> str:
        drawn = (each for each in self._marked.drawing.all() if each.has(sketch_marks.TITLE))
        return next((each.words for each in drawn), "")

    def _review(self) -> Review | None:
        return sketch_reviews.latest(self._held, str(self._request.get("id")))

    # --- what is said, and of what -------------------------------------------------------------

    def _placed(self, review: Review | None) -> list[Placed]:
        """What is said of the sketch and of its things, each with what it is of."""
        if self._shows is None:
            return layer_sentences.unasked(self._drawn_from)
        return layer_sentences.of_sketch(
            self._root,
            self._held,
            self._product,
            self._sketch.data,
            self._request,
            self._drawn_from,
            review,
            self._passages(),
        )

    def _passages(self) -> dict[str, Passage]:
        try:
            return fact_passages.of_product(self._root, self._held.location, self._product)
        except Refused:
            # The backbone's data validation says what is wrong with the file. The review's own
            # quotes stand in for its passages.
            return {}

    # --- the things and the frames --------------------------------------------------------------

    def _things(self, rests: Rests, placed: Iterable[Placed], *, reviewed: bool) -> Iterable[Thing]:
        placed = list(placed)
        records = elements.by_number(self._held, self._product)
        made_up = layer_made_up.of_sketch(self._held, self._product, self._sketch.data)
        real = {
            element_values.number(each)
            for entry in requests.real(self._request)
            for each in requests.IS_REAL.ids(entry)
        }
        parts = sketches.parts(self._version)
        shown = {each.element for each in parts if each.element is not None}
        acts = (
            layer_acts.of_product(self._held, self._product, self._request, shown)
            if rests is Rests.ORIGIN
            else {}
        )
        kept, since = self._of_research()
        for number in dict.fromkeys(each.element for each in parts if each.element is not None):
            if number not in records:
                continue
            data = records[number].data
            now = sketch_element_words.of(self._held, self._request, data)
            drawn = self._drawn_from.get(number, now)
            showing = [each for each in parts if each.element == number]
            is_an_idea = self._shows == requests.HOW_IT_WAS and number not in real
            sets_the_scene = data.get(elements.MARK) == elements.SCENE
            gone = layer_since.of_element(self._start, data)
            retired = gone is not None and gone.went is Went.RETIRED
            said = (
                (of.frame if of.frame in self._frames else None, each)
                for of, each in placed
                if number in of.elements
            )
            yield Thing(
                number=number,
                name=layer_acts.called(data),
                purpose=one_line(drawn.purpose),
                how=one_line(drawn.how_it_works),
                notes=tuple(self._notes_on(number)),
                states=tuple(self._states_of(number)),
                frames=tuple(dict.fromkeys(each.frame for each in showing)),
                said=() if is_an_idea else tuple(said),
                reviewed=reviewed,
                made_up=tuple(made_up.get(number, ())),
                is_an_idea=is_an_idea,
                changed=sketch_element_words.changed_since(self._start, now),
                origin=self._origins.of(data)
                if rests is Rests.ORIGIN and not sets_the_scene and not retired
                else None,
                acts=acts.get(number, Acts()),
                inside=all(each.within for each in showing),
                whose=self._whose(drawn, records),
                dropped=tuple(one_line(each.says) for each in kept[number].dropped)
                if number in kept
                else (),
                since=since[number].said if number in since else "",
                gone=gone,
            )

    def _of_research(self) -> tuple[Mapping[int, KeptOf], Mapping[int, Since]]:
        """What the sketch's request brought of each real thing, by its element's number, and what
        the research model says otherwise since."""
        kept = real_word_file.of_request(self._held, self._request)
        if not kept:
            return {}, {}
        research = real_word_offers.of_product(self._root, self._held, self._product)
        return kept, real_word_since.of_request(research, self._held, self._request)

    def _whose(self, drawn: ElementWords, records: Mapping[int, Record]) -> str:
        """The elements the words `drawn` are taken over from, by their names."""
        numbers = dict.fromkeys(each.whose for each in drawn.said if each.whose in records)
        named = (layer_acts.called(records[each].data) for each in numbers if each is not None)
        return " and ".join(one_line(each).lower() for each in named)

    def _notes_on(self, number: int) -> Iterable[str]:
        for each in self._notes:
            if number in map(element_values.number, kinds.INVOLVES.ids(each)):
                yield one_line(as_text(each.get(requests.WORDS)) or "")

    def _states_of(self, number: int) -> Iterable[str]:
        """The states that the views of the element numbered `number` declare, each once."""
        views = (
            sketch_marks.view_in(each)
            for each in self._marked.parts
            if sketch_marks.shown(each) == number
        )
        named = ((view.get(sketch_marks.STATES) or "").split() for view in views if view)
        return dict.fromkeys(state for states in named for state in states)

    def _framed(
        self, rests: Rests, placed: Iterable[Placed], drawn: Iterable[int], *, reviewed: bool
    ) -> Iterable[Frame]:
        placed, drawn = list(placed), set(drawn)
        asked = {each.get(requests.NUMBER): each for each in requests.frames(self._request)}
        for frame in self._marked.frames:
            number = sketch_marks.number(frame.get(sketch_marks.FRAME))
            if number is None:
                continue
            captions = (each.words for each in frame.all() if each.has(sketch_marks.CAPTION))
            words = one_line(as_text(asked.get(number, {}).get(requests.WORDS)) or "")
            caption = layer_captions.without_its_number(next(captions, ""), number)
            yield Frame(
                number,
                caption or words,
                tuple(
                    each for of, each in placed if of.frame == number and not of.elements & drawn
                ),
                reviewed,
                reworded=rests is Rests.EVIDENCE
                and bool(caption)
                and not layer_captions.says_the_same(caption, words),
            )

    # --- what the review of the pictures found, and what the section opens with ----------------

    def _pictures(self) -> tuple[SeenInPictures, ...]:
        review = sketch_picture_reviews.of_drawing(
            self._root, self._held, self._sketch, self._version
        )
        if isinstance(review, str):
            return ()
        return tuple(
            SeenInPictures(
                where=each.where,
                found=each.said,
                words="Something a passage that addresses an AI tells" if hidden else each.words,
                why="" if hidden else each.why,
                quotes=tuple(quote for quote in each.quotes if not quote.addresses_an_ai),
                held_back=hidden + (1 if hidden else 0),
            )
            for each in review.found
            for hidden in (sum(1 for quote in each.quotes if quote.addresses_an_ai),)
        )

    def _opens(
        self, rests: Rests, review: Review | None, things: Iterable[Thing], held_back: int
    ) -> Iterable[str]:
        changed = [each.name.lower() for each in things if each.changed]
        if changed:
            yield f"The words of the {joined(changed)} changed since the sketch was drawn."
        if gone := [each.name.lower() for each in things if each.gone and each.gone.since]:
            yield f"Retired or moved in the product since the sketch was drawn: {joined(gone)}."
        if since := [each.name.lower() for each in things if each.since]:
            yield f"What research says of the {joined(since)} changed since the sketch was drawn."
        if rests is Rests.ORIGIN:
            yield from self._opens_on_origins(things, held_back)
            return
        if self._shows is None:
            yield (
                "Nobody asked whether this sketch shows a real thing, so nothing in it was "
                "checked against what research found."
            )
            return
        if review is None or review.not_reviewed is not None:
            why = review.not_reviewed if review is not None else sketch_review_lines.NONE_KEPT
            yield f"Its words were not checked against what research found: {one_line(why or '')}."
        else:
            yield f"Checked against what research found on {_day(review.data)}."
            yield from (
                f"{capital(each)}." for each in sketch_review_lines.not_taken_in(review.data, "")
            )
            if newer := sketch_review_lines.newer(self._root, self._held, self._product, review):
                many = count(newer, "passage", "passages")
                yield f"Quoted by research since, and not read: {many}."
        pictures = sketch_picture_reviews.of_drawing(
            self._root, self._held, self._sketch, self._version
        )
        why_not = pictures if isinstance(pictures, str) else pictures.not_reviewed
        if why_not is not None:
            yield f"Its pictures were not checked: {one_line(why_not)}."
        elif not isinstance(pictures, str):
            yield from (f"Not looked at: {each}." for each in pictures.not_seen)
        yield _READ_BY_A_TOOL
        if held_back:
            yield _HELD_BACK.format(held_back)

    def _opens_on_origins(self, things: Iterable[Thing], held_back: int) -> Iterable[str]:
        said = {each.name.lower(): each.origin for each in things if each.origin is not None}
        if since := [name for name, origin in said.items() if origin.changed]:
            yield f"Where the {joined(since)} comes from changed since the sketch was drawn."
        reads = [n for n, o in said.items() if any(each.changed for each in o.after)]
        if reads:
            yield f"What research says of what the {joined(reads)} takes after changed."
        yield "It is the product as it stood when this page was built."
        if any(each.said for origin in said.values() for each in origin.after):
            yield _READ_BY_A_TOOL
        if held_back:
            yield _HELD_BACK.format(held_back)


def _day(review: Mapping[str, Any]) -> str:
    at = shaping.moment(review.get(fact_reviews.AT))
    return f"{at.day} {at:%B %Y}" if at is not None else "a day it does not say"
