"""The figure's caption and its source, set at a line length that reads with ease
(visual-communication DEC-008 point 2, DEC-022 point 5; #4018, #4017).

- Under a brand that gives `size.line`, as the neutral brand does, no line of a caption of
  two sentences runs past it, in English and in Czech. The caption keeps its left edge at
  the diagram's, and the diagram keeps the figure's whole width between its margins.
- A source stands under the caption, at the diagram's left edge and as wide at most as a
  caption's line, with a wider gap over it than the caption has. With no caption it stands
  where the caption would. A figure that gives no source ends under its caption, and one
  that gives neither ends under its diagram.
- Under a brand that gives the role no value, the role takes the value of `size.figure`,
  so in a figure that stands alone, as wide as that, a caption and a source run as wide as
  the diagram.

Each figure is read and drawn from a project's files, through the pipeline every command
draws a piece by. Run in this process (`tests/in_process.py`); it starts no `pkit`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load
from tests.visual_communication_project import (
    TEST_BRAND,
    bound,
    copy_library,
    hold_shipped,
    project,
    write,
    write_list,
    write_piece,
    yaml_text,
)
from tests.visual_engine import frame

(pl,) = load("visual-communication", "pipeline")

PIECE = "drawn"
PAGE = "figure"
DIAGRAM = "figure/body"
CAPTION = "figure/caption"
SOURCE = "figure/source"
LANGUAGES = ("en", "cs")

#: A caption of two sentences, by its language, each longer than the diagram is wide.
CAPTIONS = {
    "en": "A turn starts with what a person asks and ends once the change has landed. "
    "Each step hands the next one everything it needs, so nobody has to ask twice.",
    "cs": "Každé kolo začíná tím, co člověk zadá, a končí, jakmile je změna přijata. "
    "Každý krok předá dalšímu vše, co potřebuje, takže se nikdo nemusí ptát dvakrát.",
}

#: A source by its language, each longer than a line of the neutral brand.
SOURCES = {
    "en": "Source: the team's working agreement of March 2026, read together with the notes of "
    "the four planning meetings that led to it.",
    "cs": "Zdroj: pracovní dohoda týmu z března 2026, čtená spolu se zápisy ze čtyř "
    "plánovacích schůzek, které k ní vedly.",
}


def figure_piece(root: Path, brand: str, brand_version: str, **texts: dict[str, str]) -> Path:
    """The figure `PIECE` in the project at `root`, in each of `LANGUAGES`, under `brand`: a card
    as its diagram, with each field of `texts`, such as `caption`, given by its language."""
    lock = {name: hold_shipped(root, name).version for name in ("foundations", "starter")}
    write_piece(
        root,
        PIECE,
        brand=brand,
        languages=list(LANGUAGES),
        lock={**lock, brand: brand_version},
    )
    body = {"use": "starter/card", "head": "1", "text": "2"}
    for language in LANGUAGES:
        given = {field: by_language[language] for field, by_language in texts.items()}
        content = bound("content", body=body, **given)
        write(root / f"visual/pieces/{PIECE}/content.{language}.yaml", yaml_text(content))
    return root


def drawn(root: Path, language: str) -> tuple[Any, dict[str, float]]:
    """The scene of the figure in `language`, with no finding, and the lengths its brand gives
    the shared dimensions, by role."""
    piece = pl.read_piece(root, "visual", PIECE)
    figure = pl.Project(piece, piece.lock, pl.Held(root, "visual"))
    results = dict(figure.scenes(facts=piece.stand_ins))
    assert results[language].findings == []
    lengths = {
        role: token["values"]["default"]["value"]
        for role, token in figure.values()["tokens"].items()
        if token["type"] == "dimension"
    }
    return results[language], lengths


def bottom(result: Any, trace: str) -> float:
    """How far down the page an element's frame ends."""
    _, down, _, high = frame(result, trace)
    return down + high


def lines_of(result: Any, trace: str) -> list[dict[str, Any]]:
    """The lines a text is drawn in."""
    text = result.scene.find(trace)
    assert text is not None
    return text.properties["lines"]


def on_neutral(
    tmp_path: Path, language: str, **texts: dict[str, str]
) -> tuple[Any, dict[str, float]]:
    """`drawn`, of a figure with `texts` under the neutral brand."""
    root = project(tmp_path)
    neutral = hold_shipped(root, "neutral").version
    return drawn(figure_piece(root, "neutral", neutral, **texts), language)


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_line_of_a_caption_runs_past_the_brands_length_of_a_line(
    tmp_path: Path, language: str
) -> None:
    """The neutral brand gives `size.line`, a length shorter than its figure is wide."""
    result, lengths = on_neutral(tmp_path, language, caption=CAPTIONS)
    lines = lines_of(result, CAPTION)
    assert " ".join(line["text"] for line in lines) == CAPTIONS[language]
    assert max(line["width"] for line in lines) <= lengths["size.line"]
    across, _, wide, _ = frame(result, DIAGRAM)
    assert frame(result, CAPTION)[0] == across
    assert wide == lengths["size.figure"] - 2 * lengths["space.3"]


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_source_stands_under_the_caption_at_its_left_edge_and_measure(
    tmp_path: Path, language: str
) -> None:
    result, lengths = on_neutral(tmp_path, language, caption=CAPTIONS, source=SOURCES)
    lines = lines_of(result, SOURCE)
    assert " ".join(line["text"] for line in lines) == SOURCES[language]
    assert len(lines) > 1
    assert max(line["width"] for line in lines) <= lengths["size.line"]
    across, down, _, _ = frame(result, SOURCE)
    assert across == frame(result, CAPTION)[0] == frame(result, DIAGRAM)[0]
    assert down == bottom(result, CAPTION) + 2 * lengths["space.2"]
    assert bottom(result, PAGE) == bottom(result, SOURCE) + lengths["space.3"]


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_source_with_no_caption_stands_where_the_caption_would(
    tmp_path: Path, language: str
) -> None:
    result, lengths = on_neutral(tmp_path, language, source=SOURCES)
    assert result.scene.find(CAPTION) is None
    across, down, _, _ = frame(result, SOURCE)
    assert across == frame(result, DIAGRAM)[0]
    assert down == bottom(result, DIAGRAM) + lengths["space.2"]
    assert bottom(result, PAGE) == bottom(result, SOURCE) + lengths["space.3"]


@pytest.mark.parametrize(
    ("texts", "last"), [({"caption": CAPTIONS}, CAPTION), ({}, DIAGRAM)], ids=["caption", "neither"]
)
def test_a_figure_with_no_source_leaves_no_room_for_one(
    tmp_path: Path, texts: dict[str, dict[str, str]], last: str
) -> None:
    """It ends one margin under the last thing it draws, as before the figure took a source."""
    result, lengths = on_neutral(tmp_path, "en", **texts)
    assert result.scene.find(SOURCE) is None
    assert bottom(result, PAGE) == bottom(result, last) + lengths["space.3"]


@pytest.mark.parametrize(
    ("field", "texts", "trace"), [("caption", CAPTIONS, CAPTION), ("source", SOURCES, SOURCE)]
)
def test_with_no_length_of_a_line_a_text_of_a_figure_alone_is_as_wide_as_its_diagram(
    tmp_path: Path, field: str, texts: dict[str, str], trace: str
) -> None:
    """The test brand gives `size.line` no value, so the role takes that of `size.figure`,
    the width of a figure that stands alone."""
    root = project(tmp_path)
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    listed = {"source": {"kind": "project"}, "versions": {"1.0.0": {"released": False}}}
    write_list(root, {"test-brand": listed})
    result, lengths = drawn(figure_piece(root, "test-brand", "1.0.0", **{field: texts}), "en")
    assert lengths["size.line"] == lengths["size.figure"]
    diagram, text = frame(result, DIAGRAM), frame(result, trace)
    assert (text[0], text[2]) == (diagram[0], diagram[2])
