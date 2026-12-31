"""The short name a field picture is shown by where many stand together (DEC-013 point 1), such as
"Lever machine" for "Lever espresso machine, seen from the left". The agent that looks gives one. A
picture looked at before it did has none, and nobody looked at some, so theirs is cut here from what
is said of the picture, each time it is read, and no record holds it."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from _lib.common.plain_text import capital, first_words, one_line
from _lib.pictures import field_pictures
from _lib.pictures.looking import picture_description as form
from _lib.research import sentences

#: The name of a picture of which nothing is said that a name could be cut from.
UNNAMED = "Unnamed picture"

#: The most words of a name that is cut here.
_MOST = 6

#: What ends the main thing's name in a title: a comma, a semicolon or a colon, but for one inside a
#: number such as `1,200` or `1:20`, and a bracket.
_CLAUSE_ENDS = re.compile(r"(?<!\d)[,;:]|[,;:](?!\d)|[(\[{]")

#: The words that join more to the main thing's name, and how many words stand before one that ends
#: it, so that "Cup on a saucer" stays whole.
_JOINING = frozenset(
    {"with", "in", "on", "under", "over", "at", "by", "of", "for", "from", "to", "inside", "near"}
    | {"behind", "beside", "aboard", "looking", "seen", "showing", "held", "used", "reading"}
)
_BEFORE_JOINING = 2


def of(description: Mapping[str, Any] | None, caption: str) -> str:
    """The short name to show for a picture, by its `description`, None where nobody looked, and its
    `caption`: the one the agent that looked gave; else one cut from its title or, where it has
    none, from the first thing named in it, or from what is visible where nothing is; and, where
    nobody looked, the caption's first words. Never empty."""
    if description is None:
        words = "" if caption == field_pictures.NO_WORDS else _first_sentence(caption)
        name = first_words(words, _MOST)
    else:
        name = one_line(description.get(form.SHORT_NAME) or "") or _main_thing(_said(description))
    return capital(name) or UNNAMED


def _said(description: Mapping[str, Any]) -> str:
    """What says best which picture this is, where the agent that looked gave no short name."""
    if title := description.get(form.TITLE):
        return title
    things = description[form.THINGS]
    return things[0][form.NAME] if things else description[form.VISIBLE]


def _main_thing(said: str) -> str:
    """The name `said` opens with, without what tells the thing apart."""
    sentence = _first_sentence(said)
    end = _CLAUSE_ENDS.search(sentence, 1)
    words = (sentence[: end.start()] if end else sentence).split()
    joining = (
        at for at, word in enumerate(words) if at >= _BEFORE_JOINING and word.lower() in _JOINING
    )
    return first_words(" ".join(words[: next(joining, len(words))]), _MOST)


def _first_sentence(words: str) -> str:
    """The first sentence of `words`, which the full stop of an abbreviation or of a number sign
    does not end."""
    return next(iter(sentences.split(one_line(words))), "")
