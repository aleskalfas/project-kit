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


@pytest.mark.parametrize(
    ("prose", "told"),
    [
        (f"Two levers stood left. They were long {A}.", ["Two levers stood left. They were long."]),
        (
            f"Two levers stood left {A}. They were long {A}. Its grip was wood {A}.",
            ["Two levers stood left. They were long. Its grip was wood."],
        ),
        (f"The bar was high {B}. “This” helped {A}.", ["The bar was high. “This” helped."]),
        (
            f"Two levers stood left.\n\nThey were long {A}.",
            ["Two levers stood left. They were long."],
        ),
        (f"Both were found:\n- They were long {A}.", ["Both were found: They were long."]),
        (f"- A lever stood left.\n- It was long {A}.", ["It was long."]),
        (f"- A lever stood left. It was long {A}.", ["A lever stood left. It was long."]),
        (f"- A lever stood left.\n\nThey were long {A}.", ["They were long."]),
        (f"The bar was high.\n\n## Two levers\n\nThey were long {A}.", ["They were long."]),
        (f"## Two levers\nThey were long {A}.", ["They were long."]),
        (f"**Two levers**\n\nThey were long {A}.", ["They were long."]),
        (f"They were long {A}.", ["They were long."]),
        (f"The bar was high. Italy made it {A}.", ["Italy made it."]),
        (f"The bar - it was high - stood left {A}.", ["The bar - it was high - stood left."]),
    ],
)
def test_a_sentence_that_points_back_stands_with_the_one_before_it(
    prose: str, told: list[str]
) -> None:
    assert pd.LIB["sentences"].citing(prose, {"lever-page"}) == told
