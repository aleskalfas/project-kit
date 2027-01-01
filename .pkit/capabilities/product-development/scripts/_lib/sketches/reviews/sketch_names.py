"""Which sentences of a proposal name something real (product-development DEC-015 point 1): by the
name of a real element, by the name of the real thing it shows, or by the last word of the element's
name, as "the tap" says a `steam-tap`, where no element that is the person's own idea ends in the
same word. Only what is told by its name is found: a run that judges the sentence is asked about the
rest."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from _lib.common import written_words
from _lib.common.plain_text import one_line

#: The words of a name, each in one spelling.
Name = tuple[str, ...]

#: How a name in the plural ends beside the same name for one.
_ENDINGS = ("", "s", "es")

#: What a sentence that only asks ends in, whatever its script. It says nothing of what it names.
_ASKS = ("?", "\N{FULLWIDTH QUESTION MARK}", "\N{ARABIC QUESTION MARK}")

#: What may close a sentence after its last sign.
_CLOSES = "\"') \N{RIGHT DOUBLE QUOTATION MARK}\N{RIGHT SINGLE QUOTATION MARK}"


def of(
    real_elements: Iterable[str], real_things: Iterable[str], ideas: Iterable[str]
) -> frozenset[Name]:
    """What names something real, from the names of the real elements, those of the things they
    show, and those of the elements that are the person's own idea."""
    elements = [_words(each) for each in real_elements]
    own = {words[-1] for each in ideas if (words := _words(each))}
    last = {words[-1:] for words in elements if words and words[-1] not in own}
    return frozenset({*elements, *map(_words, real_things), *last} - {()})


def says_of_one(sentence: str, names: frozenset[Name]) -> bool:
    """Whether `sentence` names one of `names` and does more than ask."""
    if one_line(sentence).rstrip(_CLOSES).endswith(_ASKS):
        return False
    words = _words(sentence)
    return any(
        _names(words[at : at + len(name)], name)
        for name in names
        for at in range(len(words) - len(name) + 1)
    )


def _names(words: Sequence[str], name: Name) -> bool:
    *before, last = words
    return tuple(before) == name[:-1] and last in {f"{name[-1]}{end}" for end in _ENDINGS}


def _words(text: str) -> Name:
    parted = written_words.of(text.replace("-", " "))
    alike = (written_words.alike(written_words.without_possessive(each)) for each in parted)
    return tuple(each for each in alike if each)
