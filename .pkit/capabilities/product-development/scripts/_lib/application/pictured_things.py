"""The used things of a product's field places that its pictures show, each with its pictures from
every report, and the words a person may look for a picture by, those things' other names among them
(product-development DEC-010 point 10; DEC-012 point 1)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from _lib.application.all_pictures import AllPictures, Picture
from _lib.common.plain_text import one_line
from _lib.pictures import field_pictures


@dataclass(frozen=True)
class PicturedThing:
    """A used thing that a picture shows: its id, its name, that of its place, the other names it
    goes by, the labels of its pictures, and how many reports keep them."""

    id: str
    name: str
    place: str
    other_names: tuple[str, ...]
    pictures: tuple[str, ...]
    reports: int


def of(found: AllPictures) -> tuple[PicturedThing, ...]:
    """Each used thing the pictures `found` show, by its place's number and its own."""
    shown = {at.thing.id: at for each in found.pictures for at in each.at_places}
    held: dict[str, list[str]] = {thing_id: [] for thing_id in sorted(shown)}
    reports: dict[str, set[str]] = {thing_id: set() for thing_id in shown}
    for report in found.reports:
        for picture in report.pictures:
            for at in picture.at_places:
                held[at.thing.id].append(picture.label)
                reports[at.thing.id].add(report.id)
    return tuple(
        PicturedThing(
            id=thing_id,
            name=one_line(shown[thing_id].thing.name),
            place=one_line(shown[thing_id].place.name),
            other_names=tuple(one_line(each.name) for each in shown[thing_id].thing.other_names),
            pictures=tuple(labels),
            reports=len(reports[thing_id]),
        )
        for thing_id, labels in held.items()
    )


def searched_by(picture: Picture) -> tuple[str, ...]:
    """What a person may look for `picture` by: its names, the things named in it, its page's words
    with it, its models, and each used thing it shows with its other names. What another of these
    says already is left out, whatever its case."""
    kept = picture.kept
    caption = kept.caption.words
    return _each_once(
        [
            kept.title or "",
            picture.short_name,
            "" if caption == field_pictures.NO_WORDS else caption,
            *(thing.name for thing in kept.things),
            *(kept.of.names if kept.of is not None else ()),
            *(
                name
                for at in picture.at_places
                for name in (at.thing.name, *(each.name for each in at.thing.other_names))
            ),
        ]
    )


def _each_once(said: Iterable[str]) -> tuple[str, ...]:
    kept: list[str] = []
    words = [each for each in map(one_line, said) if each]
    for each in sorted(words, key=len, reverse=True):
        if not any(f" {each} ".casefold() in f" {longer} ".casefold() for longer in kept):
            kept.append(each)
    return tuple(kept)
