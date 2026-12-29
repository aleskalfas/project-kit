"""Strokes drawn to join across lines, and where they meet (visual-communication DEC-053 point
1, DEC-081).

- **The characters drawn to join** (`JOINING`). The set a font draws to join the next line's,
  which the check of letters across lines leaves out (`letters`) and which the look's reads
  take, one set for both (DEC-081 point 2). A change to it changes both.
- **By its cluster** (`clusters`). A character drawn to join counts as one only where its
  cluster, the characters the renderer draws as one, holds characters drawn to join alone. So
  a stroke that carries a combining mark counts as a letter.
- **A meet** (`met`). A pixel of a span's counted ink, hidden on the page, that the span's
  own characters drawn to join and the line after's both draw, the span's as dark as its own
  letters drawn alone and the line after's as dark as all that line's letters drawn alone,
  where the line after's ink is not hidden wholly. A read counts it as shown when it weighs a
  loss by its size, and reads islands on the page as it is (DEC-081 points 1 and 2).
- **Held to the page's drawing** (`held`). A draw of characters drawn to join that draws a
  pixel darker than the letters of the same span, or of the line after, drawn alone draw it
  moved or changed a character, so the read finds no meet in that span: the cautious side
  (DEC-081 point 2).

Each read gives it its draws as a darkness for each pixel of its counted ink, as `islands`
takes them, drawn black on white, and how much of each pixel's ink the page drawn whole shows
of the line after. It stands on the standard library alone, so a read that needs no other tool
pays nothing for it.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Collection, Mapping

from _lib.islands import ALL, Pixel

#: The characters a font draws to join the next line's (DEC-053 point 1): Unicode's Box
#: Drawing, its Block Elements, and the pieces of a tall bracket or integral, each a range of
#: code points, both ends included.
JOINING = ((0x2500, 0x257F), (0x2580, 0x259F), (0x2320, 0x2321), (0x239B, 0x23B3))

#: The categories of a character drawn with the one before it: a combining mark of any kind.
MARKS = ("Mn", "Mc", "Me")

#: The characters that hold the one before and the one after in one cluster, and those drawn
#: with the one before them: the zero-width joiner, and the variation selectors.
JOINER = "\u200d"
SELECTORS = ((0xFE00, 0xFE0F), (0xE0100, 0xE01EF))


def joins(character: str) -> bool:
    """Whether `character` is one a font draws to join the next line's (`JOINING`)."""
    point = ord(character)
    return any(low <= point <= high for low, high in JOINING)


def clusters(said: str) -> list[str]:
    """`said` in its clusters, in order: each character with the combining marks, variation
    selectors and joined characters drawn with it."""
    found: list[str] = []
    for character in said:
        if found and (_drawn_with_the_one_before(character) or found[-1].endswith(JOINER)):
            found[-1] += character
        else:
            found.append(character)
    return found


def drawn_to_join(cluster: str) -> bool:
    """Whether `cluster` counts as drawn to join: it holds characters drawn to join alone."""
    return bool(cluster) and all(joins(character) for character in cluster)


def holds_one(said: str) -> bool:
    """Whether `said` holds a cluster drawn to join."""
    return any(drawn_to_join(cluster) for cluster in clusters(said))


def held(drawn: Mapping[Pixel, int], letters: Mapping[Pixel, int]) -> bool:
    """Whether a draw of characters drawn to join, `drawn`, lies where the page draws them:
    it draws no pixel darker than the letters of the same span, or of the line after, drawn
    alone, `letters`, draw it. Each gives the darkness of each pixel of its counted ink."""
    return all(dark >= letters.get(pixel, ALL) for pixel, dark in drawn.items())


def met(
    hidden: Collection[Pixel],
    own: Mapping[Pixel, int],
    own_letters: Mapping[Pixel, int],
    after: Mapping[Pixel, int],
    after_letters: Mapping[Pixel, int],
    after_shows: Mapping[Pixel, int],
) -> frozenset[Pixel]:
    """The meets among `hidden`, the pixels of a span's counted ink the page drawn whole hides
    wholly (DEC-081 point 2). `own` and `own_letters` are the span's characters drawn to join
    and all its letters, each drawn alone; `after` and `after_letters` the line after's; each
    the darkness of each pixel of its counted ink. `after_shows` gives how much of the line
    after's ink the page drawn whole shows at each pixel, from 0, hidden wholly, to
    `islands.ALL`. Where either draw of characters drawn to join is not `held` to the letters of
    the same span, or of the line after, there is none."""
    if not (held(own, own_letters) and held(after, after_letters)):
        return frozenset()
    return frozenset(
        pixel
        for pixel in hidden
        if pixel in own
        and own[pixel] <= own_letters.get(pixel, ALL)
        and pixel in after
        and after[pixel] <= after_letters.get(pixel, ALL)
        and after_shows.get(pixel, 0) > 0
    )


def _drawn_with_the_one_before(character: str) -> bool:
    point = ord(character)
    return (
        unicodedata.category(character) in MARKS
        or character == JOINER
        or any(low <= point <= high for low, high in SELECTORS)
    )
