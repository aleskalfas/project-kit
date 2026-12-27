"""The sentences product-development reads out of a report's findings to show which cite a page
(`_lib/sentences.py`): where one ends, and the citations taken out of it."""

from __future__ import annotations

import pytest

from tests import product_development_world as pd

A, B = "[ev:lever-page]", "[ev:gauge-page]"


@pytest.mark.parametrize(
    ("prose", "told"),
    [
        (f"It stood left {A}. It was long {B}.", ["It stood left."]),
        (f"It stood left. {A} It was long. {B}", ["It stood left."]),
        (f"It stood\nleft {A}, {B}.", ["It stood left."]),
        (f"It stood left ({A} and {B}), by the tap.", ["It stood left, by the tap."]),
        (f'One says "it stood left." {A} Another does not.', ['One says "it stood left."']),
        (f"It was approx. 10 cm long, by Mr. Baker and A. Smith {A}.", None),
        (f"It was 3.5 cm wide, e.g. Near the grip {A}.", None),
        (f"## Levers\n\n- It stood left {A}.\n- It was long {B}.", ["It stood left."]),
        (f"1. It stood left {A}\n2. It was long {B}", ["It stood left"]),
        (f"It stood left {A}. It stood left {A}.", ["It stood left."]),
        (f"It was long. {B}", []),
        (A, []),
        ("", []),
    ],
)
def test_the_sentences_that_cite_a_page_are_told_whole_and_without_their_citations(
    prose: str, told: list[str] | None
) -> None:
    whole = [prose.replace(f" {A}", "")]
    assert pd.LIB["sentences"].citing(prose, {"lever-page"}) == (whole if told is None else told)
