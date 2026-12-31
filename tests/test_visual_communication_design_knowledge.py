"""The design knowledge's topic on drawing an emblem or a scene, and the drawings that show its
level (visual-communication DEC-097 point 8): a designer is told to draw to them, so each keeps
the rules on a drawing's file it teaches, and stands on a dark ground as on a light one."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_viewing_browser import real_browser

produce, svg_drawings, png = load("visual-communication", "produce.py", "svg_drawings", "png")

KNOWLEDGE = (
    Path(__file__).resolve().parent.parent
    / ".pkit/capabilities/visual-communication/design-knowledge"
)
LEVEL = KNOWLEDGE / "lanterns"


def test_the_index_names_every_topic() -> None:
    index = (KNOWLEDGE / "README.md").read_text(encoding="utf-8")
    topics = {file.name for file in KNOWLEDGE.glob("*.md")} - {"README.md"}
    assert {name for name in topics if f"]({name})" not in index} == set()


def test_the_topic_names_every_drawing_of_the_level() -> None:
    topic = (KNOWLEDGE / "emblems-and-scenes.md").read_text(encoding="utf-8")
    shipped = {file.name for kind in ("*.svg", "*.jpg") for file in LEVEL.glob(kind)}
    assert shipped
    assert {name for name in shipped if f"](lanterns/{name})" not in topic} == set()


@pytest.mark.parametrize("file", sorted(LEVEL.glob("*.svg")), ids=lambda file: file.stem)
def test_a_drawing_of_the_level_keeps_the_rules_on_its_file(file: Path) -> None:
    drawing = svg_drawings.read(file.read_bytes())
    assert drawing.problems == ()
    assert set(drawing.used) == set(drawing.colours)


@real_browser
def test_a_paper_shadow_on_a_dark_ground_is_no_pale_rim(tmp_path: Path) -> None:
    """The paper's texture is laid over the see-through shadow too. Blended rather than
    multiplied, it whitens the shadow, which then glows round the sheet on a dark ground."""
    (tmp_path / ".pkit/capabilities/visual-communication").mkdir(parents=True)
    shown = run_main(produce, "--drawing", str(LEVEL / "cut-paper.svg"), cwd=tmp_path)
    if "a sandbox stopped the browser" in shown.stderr:
        pytest.skip(shown.stderr)
    assert shown.returncode == 0, shown.stdout + shown.stderr

    picture = png.read(next(tmp_path.rglob("cut-paper/dark.png")).read_bytes())
    samples = png.samples(picture)
    # A row through the large showing, below the middle, from the page's right edge inwards.
    row = 620 * picture.row
    reds = [samples[row + x * picture.channels] for x in range(picture.width)][::-1]
    sheet = next(at for at, red in enumerate(reds) if red > 90)
    ground = reds[0]
    shadow = reds[sheet - 30 : sheet - 3]
    assert max(shadow) < ground + 15, shadow
