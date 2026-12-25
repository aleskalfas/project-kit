"""The figure's caption, set at a line length that reads with ease (visual-communication
DEC-008 point 2, DEC-022 point 5; #4018).

- Under a brand that gives `size.line`, as the neutral brand does, no line of a caption of
  two sentences runs past it, in English and in Czech. The caption keeps its left edge at
  the diagram's, and the diagram keeps the figure's whole width between its margins.
- Under a brand that gives the role no value, the role takes the value of `size.figure`,
  so in a figure that stands alone, as wide as that, the caption runs as wide as the diagram.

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

PIECE = "captioned"
DIAGRAM = "figure/body"
CAPTION = "figure/caption"

#: A caption of two sentences, by its language, each longer than the diagram is wide.
CAPTIONS = {
    "en": "A turn starts with what a person asks and ends once the change has landed. "
    "Each step hands the next one everything it needs, so nobody has to ask twice.",
    "cs": "Každé kolo začíná tím, co člověk zadá, a končí, jakmile je změna přijata. "
    "Každý krok předá dalšímu vše, co potřebuje, takže se nikdo nemusí ptát dvakrát.",
}


def captioned(root: Path, brand: str, brand_version: str) -> Path:
    """The figure `captioned` in the project at `root`, in each language of `CAPTIONS`, under
    `brand`: a card as its diagram, over the language's caption."""
    lock = {name: hold_shipped(root, name).version for name in ("foundations", "starter")}
    write_piece(
        root,
        PIECE,
        brand=brand,
        languages=list(CAPTIONS),
        lock={**lock, brand: brand_version},
    )
    body = {"use": "starter/card", "head": "1", "text": "2"}
    for language, caption in CAPTIONS.items():
        content = bound("content", body=body, caption=caption)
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


@pytest.mark.parametrize("language", sorted(CAPTIONS))
def test_no_line_of_a_caption_runs_past_the_brands_length_of_a_line(
    tmp_path: Path, language: str
) -> None:
    """The neutral brand gives `size.line`, a length shorter than its figure is wide."""
    root = project(tmp_path)
    neutral = hold_shipped(root, "neutral").version
    result, lengths = drawn(captioned(root, "neutral", neutral), language)
    caption = result.scene.find(CAPTION)
    assert caption is not None
    lines = caption.properties["lines"]
    assert " ".join(line["text"] for line in lines) == CAPTIONS[language]
    assert max(line["width"] for line in lines) <= lengths["size.line"]
    across, _, wide, _ = frame(result, DIAGRAM)
    assert frame(result, CAPTION)[0] == across
    assert wide == lengths["size.figure"] - 2 * lengths["space.3"]


def test_with_no_length_of_a_line_the_caption_of_a_figure_alone_is_as_wide_as_its_diagram(
    tmp_path: Path,
) -> None:
    """The test brand gives `size.line` no value, so the role takes that of `size.figure`,
    the width of a figure that stands alone."""
    root = project(tmp_path)
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    listed = {"source": {"kind": "project"}, "versions": {"1.0.0": {"released": False}}}
    write_list(root, {"test-brand": listed})
    result, lengths = drawn(captioned(root, "test-brand", "1.0.0"), "en")
    assert lengths["size.line"] == lengths["size.figure"]
    diagram, caption = frame(result, DIAGRAM), frame(result, CAPTION)
    assert (caption[0], caption[2]) == (diagram[0], diagram[2])
