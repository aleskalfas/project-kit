"""How a product's sketches look (product-development DEC-007 point 6): the style file and its
reference drawing written with the product's first sketch request, as copies of those the capability
ships; the words changed only on the person's yes, a section at a time, with who and when; a start
of a sketcher keeping the fingerprint of the style it was given (DEC-008 point 4); and a split
copying both files as they stand (DEC-006 point 6)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.product_development_library import LIB
from tests.product_development_world import DECIDED, PERSON, PRODUCT, World, kept, ok, snapshot

SKETCHES = LIB / "sketches"
WORDS = f"{pd.FOLDER}/{PRODUCT}--sketch-style.md"
DRAWING = f"{pd.FOLDER}/{PRODUCT}--sketch-style.html"
SCREEN = f"{PRODUCT}--el-001-booking-screen"
REQUEST = f"{PRODUCT}--rq-001-booking-screen"
THICKER = "Main shapes are 2 units thick, and details 1.4."


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A product with one element, and no sketch asked for yet."""
    world = pd.world(tmp_path, monkeypatch)
    with_an_element(world)
    return world


@pd.set_up_once
def with_an_element(world: World) -> None:
    pd.started(world)
    words = ("--name", "booking-screen", "--mark", "product", "--purpose", "Books a mechanic")
    ok(world, "element_new", PRODUCT, *words, DECIDED)


def asking(slug: str = "booking-screen") -> tuple[str, ...]:
    words = ("--slug", slug, "--kind", "sketch", "--serves", PRODUCT, "--question", "How?")
    return (PRODUCT, *words, *pd.AN_IDEA, "--elements", SCREEN)


def change(section: str = "Lines", words: str = THICKER) -> tuple[str, ...]:
    return (PRODUCT, "--section", section, "--words", words)


def style(here: World) -> str:
    return (here.root / WORDS).read_text(encoding="utf-8")


def history(here: World) -> Any:
    """The block above the style's words, as YAML."""
    _, above, _ = style(here).split("---\n", 2)
    return pd.YAML(typ="safe").load(above)["history"]


def words_of(here: World) -> str:
    """The style's words, as its reader sees them below that block."""
    return style(here).split("---\n", 2)[2].lstrip("\n")


def start(here: World) -> Any:
    ok(here, "sketch_request_record_start", REQUEST, "--sketcher", "product-sketcher", DECIDED)
    return kept(here, f"{pd.FOLDER}/{REQUEST}.yaml")["starts"][-1]


def refused(here: World, command: str, *argv: str) -> str:
    before = snapshot(here.root)
    done = here.run(command, *argv)
    assert done.code == 1, (done.out, done.err)
    assert snapshot(here.root) == before
    return done.err


def test_the_first_request_writes_the_style_the_capability_ships(here: World) -> None:
    waiting = here.run("sketch_request_new", *asking())
    assert waiting.code == 3 and WORDS in waiting.out
    assert not (here.root / WORDS).exists()

    said = ok(here, "sketch_request_new", *asking(), DECIDED)

    assert WORDS in said and DRAWING in said
    assert words_of(here) == (SKETCHES / "default-style.md").read_text(encoding="utf-8")
    assert (here.root / DRAWING).read_bytes() == (SKETCHES / "default-style.html").read_bytes()
    [written] = history(here)
    assert written["by"] == PERSON and written["at"].startswith("2026-12-11T09:00:")


def test_a_later_request_leaves_the_products_style_as_it_is(here: World) -> None:
    ok(here, "sketch_request_new", *asking(), DECIDED)
    ok(here, "sketch_style_change", *change(), DECIDED)
    before = style(here)
    said = ok(here, "sketch_request_new", *asking("second-look"), DECIDED)
    assert WORDS not in said
    assert style(here) == before


def test_a_section_is_changed_only_on_the_persons_yes_to_its_words(here: World) -> None:
    ok(here, "sketch_request_new", *asking(), DECIDED)
    before = words_of(here)
    whole = snapshot(here.root)
    waiting = here.run("sketch_style_change", *change("lines"))
    assert waiting.code == 3
    assert THICKER in waiting.out and "1.4 to 1.6 units" in waiting.out
    assert snapshot(here.root) == whole

    no = here.run("sketch_style_change", *change(), terminal=True, answers=[False])
    assert no.code == 1
    assert snapshot(here.root) == whole

    yes = here.run("sketch_style_change", *change(), terminal=True, answers=[True])

    assert yes.code == 0, yes.err
    old = before[before.index("## Lines") : before.index("## Shading")]
    assert words_of(here) == before.replace(old, f"## Lines\n\n{THICKER}\n\n")
    first, second = history(here)
    assert "section" not in first
    assert (second["section"], second["by"]) == ("Lines", PERSON)
    assert second["at"] > first["at"]
    assert (here.root / DRAWING).read_bytes() == (SKETCHES / "default-style.html").read_bytes()


def test_the_last_section_is_changed_whole_too(here: World) -> None:
    ok(here, "sketch_style_change", *change("The page", "- One drawing, on its own."), DECIDED)
    assert words_of(here).endswith("## The page\n\n- One drawing, on its own.\n")


def test_a_style_may_be_changed_before_the_first_request(here: World) -> None:
    said = ok(here, "sketch_style_change", *change(), DECIDED)
    assert WORDS in said and DRAWING in said
    assert THICKER in words_of(here) and len(history(here)) == 2
    before = style(here)
    ok(here, "sketch_request_new", *asking(), DECIDED)
    assert style(here) == before


def test_words_the_section_holds_already_change_nothing(here: World) -> None:
    ok(here, "sketch_style_change", *change(), DECIDED)
    before = snapshot(here.root)
    said = ok(here, "sketch_style_change", *change(), DECIDED)
    assert "Nothing was changed" in said
    assert snapshot(here.root) == before


@pytest.mark.parametrize(
    ("section", "words", "named"),
    [
        ("Thickness", THICKER, "`Lines`"),
        ("Lines", "   ", "--words"),
        ("Lines", "Thin.\n\n## Shading\n\nNone.", "heading"),
        ("Lines", "# Thin", "heading"),
        ("Lines", "Thin.\n   ###\nNone.", "heading"),
    ],
)
def test_a_change_the_style_cannot_take_is_refused(
    here: World, section: str, words: str, named: str
) -> None:
    ok(here, "sketch_request_new", *asking(), DECIDED)
    assert named in refused(here, "sketch_style_change", *change(section, words), DECIDED)


@pytest.mark.parametrize("words", ["Ink is\n#3b3b3b, on\n#fafafa.", "#1 is the outline."])
def test_a_line_that_begins_with_a_colour_or_a_number_is_no_heading(
    here: World, words: str
) -> None:
    ok(here, "sketch_style_change", *change(words=words), DECIDED)
    assert f"## Lines\n\n{words}\n\n## Shading" in words_of(here)


@pytest.mark.parametrize(
    ("command", "argv"),
    [
        ("sketch_request_new", asking("second-look")),
        ("sketch_request_record_start", (REQUEST, "--sketcher", "product-sketcher")),
        ("sketch_style_change", change()),
    ],
)
def test_a_reference_drawing_written_again_is_said(
    here: World, command: str, argv: tuple[str, ...]
) -> None:
    """The words stand, so the drawing beside them alone is written."""
    ok(here, "sketch_request_new", *asking(), DECIDED)
    (here.root / DRAWING).unlink()
    words = words_of(here)

    waiting = here.run(command, *argv)
    said = ok(here, command, *argv, DECIDED)

    assert waiting.code == 3 and DRAWING in waiting.out
    assert DRAWING in said
    if command != "sketch_style_change":
        assert WORDS not in said and words_of(here) == words
    assert (here.root / DRAWING).read_bytes() == (SKETCHES / "default-style.html").read_bytes()


def test_a_style_whose_drawing_stands_says_nothing_of_it(here: World) -> None:
    ok(here, "sketch_request_new", *asking(), DECIDED)
    (here.root / WORDS).unlink()
    said = ok(here, "sketch_request_new", *asking("second-look"), DECIDED)
    assert WORDS in said and DRAWING not in said


def test_a_style_whose_block_cannot_be_read_is_refused_and_kept(here: World) -> None:
    ok(here, "sketch_request_new", *asking(), DECIDED)
    (here.root / WORDS).write_text("---\nhistory: [\n---\n\n## Lines\n\nThin.\n", encoding="utf-8")
    assert WORDS in refused(here, "sketch_style_change", *change(), DECIDED)


def test_a_start_keeps_the_fingerprint_of_the_style_it_was_given(here: World) -> None:
    ok(here, "sketch_request_new", *asking(), DECIDED)
    first = start(here)["style"]
    assert start(here)["style"] == first

    ok(here, "sketch_style_change", *change(), DECIDED)
    changed = start(here)["style"]
    assert changed != first

    back = (SKETCHES / "default-style.md").read_text(encoding="utf-8")
    lines = back[back.index("## Lines") + len("## Lines") : back.index("## Shading")].strip()
    ok(here, "sketch_style_change", *change(words=lines), DECIDED)
    assert start(here)["style"] == first, "who and when are no part of the style"

    drawing = here.root / DRAWING
    drawing.write_text(drawing.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert start(here)["style"] != first


def test_a_start_on_a_product_whose_style_is_gone_writes_it_again(here: World) -> None:
    ok(here, "sketch_request_new", *asking(), DECIDED)
    given = start(here)["style"]
    (here.root / WORDS).unlink()
    (here.root / DRAWING).unlink()
    assert start(here)["style"] == given
    assert (here.root / WORDS).is_file() and (here.root / DRAWING).is_file()


def split(here: World) -> str:
    """Split a variation off as the product `habit-cards`; the folder it takes."""
    idea = ("--slug", "paper-card", "--idea", "A card by the kettle")
    ok(here, "shaping_variation_new", PRODUCT, *idea, DECIDED)
    argv = ("--product", "habit-cards", "--why", "It sells alone")
    ok(here, "shaping_variation_split_off", f"{PRODUCT}--va-001-paper-card", *argv, DECIDED)
    return f"{pd.LOCATION}/products/habit-cards/habit-cards--sketch-style"


def test_a_split_copies_the_style_and_its_drawing_as_they_stand(here: World) -> None:
    ok(here, "sketch_style_change", *change(), DECIDED)
    drawing = here.root / DRAWING
    drawing.write_text("<!DOCTYPE html>\n<title>Our own</title>\n", encoding="utf-8")
    copy = split(here)
    assert (here.root / f"{copy}.md").read_bytes() == (here.root / WORDS).read_bytes()
    assert (here.root / f"{copy}.html").read_bytes() == drawing.read_bytes()


def test_a_split_of_a_product_with_no_style_brings_none(here: World) -> None:
    copy = split(here)
    assert not (here.root / f"{copy}.md").exists()
    assert not (here.root / f"{copy}.html").exists()


def test_the_style_is_no_file_of_another_kind(here: World) -> None:
    """A folder that holds a product's style is still the capability's own, where the
    configuration that recorded it is gone."""
    ok(here, "sketch_request_new", *asking(), DECIDED)
    shutil.rmtree((here.root / pd.CONFIG).parent)
    ok(here, "new_product", "cargo")
    assert pd.check_findings(here) == []
