"""The short name product-development shows a field picture by (`short_names.py`, DEC-013 point 1):
the one the agent that looked gave, or one cut from what is said of the picture."""

from __future__ import annotations

from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_viewer import SEEN

short_names = pd.LIB["short_names"]
NO_WORDS = pd.LIB["field_pictures"].NO_WORDS

CAPTION = "The bar in 1955"

#: A description kept before the agent gave a title or a short name.
OLDER = {key: said for key, said in SEEN.items() if key not in ("title", "short-name")}


def shown(caption: str = CAPTION, **said: Any) -> str:
    """The name of a picture whose description says this beside what an older one holds."""
    return short_names.of({**OLDER, **said}, caption)


def test_the_name_the_agent_gave_is_shown_before_any_other() -> None:
    title = "Lever espresso machine, seen from the left"
    assert shown(title=title, **{"short-name": "Lever machine"}) == "Lever machine"


@pytest.mark.parametrize(
    ("title", "name"),
    [
        ("Lever espresso machine, seen from the left", "Lever espresso machine"),
        ("Espresso machine; the lever is up", "Espresso machine"),
        ("Bar counter: cups and a machine", "Bar counter"),
        ("Steam valve (closed)", "Steam valve"),
        ("Steam valve. The handle is gone.", "Steam valve"),
        ("Barista's hand on the lever", "Barista's hand"),
        ("Pressure gauge Seen from below", "Pressure gauge"),
        ("Cup on a saucer by the machine", "Cup on a saucer"),
        ("Lever with a wooden handle", "Lever with a wooden handle"),
        ("(Left) lever machine", "(Left) lever machine"),
        ("Machine of 1,200 watts, chrome", "Machine of 1,200 watts"),
        ("Old chrome two-group lever espresso machine and grinder", None),
        ("Diagram No. 3 of a lever machine", "Diagram No. 3"),
        ("Espresso bar St. Mark, the counter", "Espresso bar St. Mark"),
        ("lever machine – seen from the left", "Lever machine"),
    ],
)
def test_a_title_is_cut_to_the_main_things_name(title: str, name: str | None) -> None:
    assert shown(title=title) == (name or "Old chrome two-group lever espresso machine…")


def test_without_a_title_the_first_thing_named_is_cut_the_same_way() -> None:
    things = [{**SEEN["things"][0], "name": name} for name in ("portafilter, with spouts", "Cup")]
    assert shown(things=things) == "Portafilter"


def test_where_nothing_is_named_what_is_visible_gives_the_name() -> None:
    assert shown(things=[], visible="A counter, seen from the street.") == "A counter"


@pytest.mark.parametrize(
    ("caption", "name"),
    [
        ("the bar in 1955, with its machine", "The bar in 1955, with its…"),
        ("Lever machine, 1955. Photo: A. Baker", "Lever machine, 1955"),
        (NO_WORDS, short_names.UNNAMED),
        ("...", short_names.UNNAMED),
    ],
)
def test_where_nobody_looked_the_captions_first_words_give_the_name(
    caption: str, name: str
) -> None:
    assert short_names.of(None, caption) == name
