"""The margin at a slide's top and foot (visual-communication DEC-082).

- **The deck's token.** The foundations being built declare `end-margin-step`, a dimension
  that defaults to the largest step of space, and the margin at a page's top and foot is two
  of it (point 1).
- **The neutral brand on a projector.** It gives the token its second-largest step there,
  and on no other size, so the margin at a slide's ends is 32 px on a projector and 64 px
  elsewhere (point 2).
- **The frames, under the neutral brand.** On a desktop, a cover and a slide are drawn as
  before. On a projector, the title stands 32 px from the top, the foot 32 px from the foot,
  and the picture gets 64 px more height and keeps its width, against the same brand giving
  the token no value. The side margin and the spaces between the groups and inside them stay
  as they are (points 1 to 3).
- **A brand that gives the token no value** draws every page as the deck drew it before, at
  every size it gives: the neutral brand with no value of its own, and the test brand
  (point 1).
- **A picture that asks for more** than a projector's slide gives is still reported (point
  5).
"""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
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
    taken,
    version_folder,
    write,
    write_list,
    write_piece,
    yaml_text,
)

pl, reading, tokens = load("visual-communication", "pipeline", "reading", "tokens")

PIECE = "talk"
TOKEN = "component.foundations.deck.end-margin-step"
#: The foundations and the neutral brand being built, which declare and give the token.
FOUNDATIONS = taken("foundations", being_built=True).version
NEUTRAL = taken("neutral", being_built=True).version

#: A slide's size under the neutral brand, at every size it gives a slide.
WIDTH, HEIGHT = 1280.0, 720.0
#: Its side margin, two of its largest step of space, at every size.
SIDE = 64.0
#: The margin at a page's top and foot: two of its largest step of space on a desktop, two
#: of its second-largest on a projector.
ENDS = {"desktop": 64.0, "projector": 32.0}
#: A version of a library the project's list holds unreleased.
UNRELEASED = {"released": False}


def block(height: str) -> dict[str, Any]:
    """A piece's own component of one box, which asks for the height `height` gives."""
    return bound(
        "component",
        status="experimental",
        about="A box that asks for a height.",
        fields={"type": "object", "properties": {}},
        preferred={"width": "=@size.figure", "height": height},
        parts={"box": {"box": {"fill": "surface"}, "width": "=:width", "height": "=:height"}},
    )


#: The piece's own pictures: one that asks for less than a projector's slide gives with a
#: lead and a footer of one line each, 458 px, and more than it gave before, 394 px; and one
#: that asks for more.
BLOCKS = {"fits": block("=@space.4 * 14"), "over": block("=@space.4 * 15")}

#: A cover with all four of its slots, and slides whose foot is a footer, a limit and a
#: footer, or nothing.
SLIDES = [
    {
        "id": "cover",
        "layout": "cover",
        "title": "A talk",
        "subtitle": "What it says.",
        "author": "Its author",
        "link": "example.org",
    },
    {
        "id": "claim",
        "layout": "slide",
        "title": "A claim",
        "lead": "Its answer.",
        "visual": {"use": "piece/fits"},
        "footer": "Where it holds.",
    },
    {
        "id": "limited",
        "layout": "slide",
        "title": "A limited claim",
        "lead": "Its answer.",
        "visual": {"use": "piece/fits"},
        "limit": "Where it stops.",
        "footer": "Where it holds.",
    },
    {"id": "bare", "layout": "slide", "title": "A bare claim", "visual": {"use": "piece/fits"}},
]


def deck_project(
    tmp_path: Path,
    *,
    brand: str = "neutral",
    sizes: tuple[str, ...] = ("desktop", "projector"),
    slides: list[dict[str, Any]] | None = None,
) -> Path:
    """A project that holds the foundations and the neutral brand being built, and the test
    brand, and the deck `talk`, a draft drawn under `brand` at `sizes`, its slides `slides`,
    else `SLIDES`."""
    root = project(tmp_path)
    hold_shipped(root, "foundations")
    hold_shipped(root, "neutral")
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    listed = dict(reading.read_yaml(root / "visual" / "libraries" / "libraries.yaml")["libraries"])
    listed["test-brand"] = {"source": {"kind": "project"}, "versions": {"1.0.0": UNRELEASED}}
    write_list(root, listed)
    version = NEUTRAL if brand == "neutral" else "1.0.0"
    fields: dict[str, Any] = {
        "top": "foundations/deck",
        "brand": brand,
        "lock": {"foundations": FOUNDATIONS, brand: version},
    }
    if brand == "neutral":
        fields["modes"] = {"device": list(sizes)}
    write_piece(root, PIECE, **fields)
    folder = root / "visual" / "pieces" / PIECE
    for name, component in BLOCKS.items():
        write(folder / "components" / f"{name}.yaml", yaml_text(component))
    content = bound("content", slides=slides if slides is not None else SLIDES)
    write(folder / "content.en.yaml", yaml_text(content))
    return root


def without_the_token(root: Path) -> None:
    """The copy of the neutral brand being built, giving the token no value at any size."""
    path = version_folder(root, "neutral", NEUTRAL) / "tokens" / "projector.tokens.json"
    held = json.loads(path.read_text(encoding="utf-8"))
    del held["component"]["foundations"]["deck"]["end-margin-step"]
    path.write_text(json.dumps(held, indent=2), encoding="utf-8")


def with_one_margin(root: Path) -> None:
    """The copy of the foundations being built, its deck drawing every page with the margin
    at its sides at its top and foot too, as it drew before the token."""
    path = version_folder(root, "foundations", FOUNDATIONS) / "components" / "deck.yaml"
    text = path.read_text(encoding="utf-8")
    for read, before in (('"=end-margin"', '"=margin"'), ("- end-margin -", "- margin -")):
        assert read in text, read
        text = text.replace(read, before)
    path.write_text(text, encoding="utf-8")


def scenes(root: Path) -> dict[str, Any]:
    """The piece's scene results, by the size each is drawn at."""
    piece = pl.read_piece(root, "visual", PIECE)
    drawn = pl.Project(piece, piece.lock, pl.Held(root, "visual"))
    found = {}
    for _, result in drawn.scenes(facts=piece.stand_ins):
        size = drawn.size_of(result.scene.size_key)
        found[size or result.scene.size_key] = result
    return found


def elements(element: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    yield element
    for child in element.get("children", []):
        yield from elements(child)


def frames(result: Any) -> dict[str, tuple[float, float, float, float]]:
    """Each element's frame in a scene, by its trace id: x, y, width, height."""
    scene = result.scene.to_dict()
    return {
        each["id"]: (each["x"], each["y"], each["width"], each["height"])
        for child in scene["children"]
        for each in elements(child)
    }


def at(found: Mapping[str, tuple[float, float, float, float]], page: str, part: str) -> Any:
    return found[f"deck/slides[{page}]/{part}"]


def bottom(frame: tuple[float, float, float, float]) -> float:
    return round(frame[1] + frame[3], 6)


# --- the token, and the neutral brand's value -----------------------------------------------


def test_the_deck_declares_the_token_defaulting_to_the_largest_step_of_space() -> None:
    deck = reading.read_yaml(
        taken("foundations", being_built=True).folder / "components" / "deck.yaml"
    )
    assert deck["tokens"]["end-margin-step"] == {"type": "dimension", "default": "{space.4}"}
    assert deck["values"]["end-margin"] == f"=@{TOKEN} * 2"
    assert deck["values"]["margin"] == "=@space.4 * 2"


@pytest.fixture(scope="module")
def neutral(tmp_path_factory: pytest.TempPathFactory) -> Any:
    """The neutral brand being built, resolved with the foundations being built."""
    root = deck_project(tmp_path_factory.mktemp("brand"))
    scope = tokens.read_scope({"foundations": version_folder(root, "foundations", FOUNDATIONS)})
    return tokens.read_brand(version_folder(root, "neutral", NEUTRAL), scope)


def test_the_neutral_brand_gives_its_second_largest_step_on_a_projector_alone(
    neutral: Any,
) -> None:
    assert neutral.findings == ()
    sizes = set()
    for combination in neutral.combinations():
        size = combination.get("device", "desktop")
        sizes.add(size)
        step = "space.3" if size == "projector" else "space.4"
        assert neutral.resolve(TOKEN, combination) == neutral.resolve(step, combination), size
    assert sizes == {"desktop", "tablet", "phone", "projector"}


# --- the frames, under the neutral brand ------------------------------------------------------


@pytest.fixture(scope="module")
def drawn(tmp_path_factory: pytest.TempPathFactory) -> dict[str, dict[str, Any]]:
    """The deck's frames at each size under the neutral brand being built, as it ships, with
    the token given no value, and with the deck drawn by one margin, as before the token."""
    shipped = deck_project(tmp_path_factory.mktemp("shipped"))
    unvalued = deck_project(tmp_path_factory.mktemp("unvalued"))
    without_the_token(unvalued)
    before = deck_project(tmp_path_factory.mktemp("before"))
    with_one_margin(before)
    return {
        "shipped": {size: frames(result) for size, result in scenes(shipped).items()},
        "unvalued": {size: frames(result) for size, result in scenes(unvalued).items()},
        "before": {size: frames(result) for size, result in scenes(before).items()},
    }


@pytest.mark.parametrize("size", ["desktop", "projector"])
def test_a_page_stands_by_its_margins_at_its_sides_and_its_ends(
    drawn: Mapping[str, Any], size: str
) -> None:
    found = drawn["shipped"][size]
    ends = ENDS[size]
    for page in ("claim", "limited", "bare"):
        title = at(found, page, "title")
        assert (title[0], title[2]) == (SIDE, WIDTH - 2 * SIDE), page
        assert title[1] == ends, page
        visual = at(found, page, "visual")
        assert (visual[0], visual[2]) == (SIDE, WIDTH - 2 * SIDE), page
    for page in ("claim", "limited"):
        assert bottom(at(found, page, "footer")) == HEIGHT - ends, page
    # Every slide's number closes its foot, the margin at the slide's foot below it. With no
    # limit, no footer and no documents, the picture reaches down to one large space above
    # the number.
    for page in ("claim", "limited", "bare"):
        assert bottom(at(found, page, "number")) == HEIGHT - ends, page
    assert bottom(at(found, "bare", "visual")) == round(at(found, "bare", "number")[1] - 32, 6)
    # The cover's link stands at its foot, its title a third of the way down, and its rule
    # as long as the side margin.
    assert bottom(at(found, "cover", "link")) == HEIGHT - ends
    assert at(found, "cover", "title")[:2] == (SIDE, HEIGHT / 3)
    assert at(found, "cover", "rule")[2] == SIDE


def test_on_a_desktop_every_page_is_drawn_as_before(drawn: Mapping[str, Any]) -> None:
    assert drawn["shipped"]["desktop"] == drawn["before"]["desktop"]


def test_on_a_projector_the_picture_gains_64_px_of_height_and_keeps_its_width(
    drawn: Mapping[str, Any],
) -> None:
    shipped, unvalued = drawn["shipped"]["projector"], drawn["unvalued"]["projector"]
    for page in ("claim", "limited", "bare"):
        x, y, width, height = at(shipped, page, "visual")
        was = at(unvalued, page, "visual")
        assert (x, width) == (was[0], was[2]), page
        assert round(height - was[3], 6) == 64, page
        # The title and the picture move up by the 32 px the top's margin gives up, and the
        # foot down by the 32 px its margin gives up.
        assert round(was[1] - y, 6) == 32, page
        assert round(at(unvalued, page, "title")[1] - at(shipped, page, "title")[1], 6) == 32
    for page in ("claim", "limited"):
        assert round(at(shipped, page, "footer")[1] - at(unvalued, page, "footer")[1], 6) == 32
    # The spaces between the groups and inside them stay: lead to title, picture to limit,
    # limit to footer.
    for found in (shipped, unvalued):
        assert round(at(found, "claim", "lead")[1] - bottom(at(found, "claim", "title")), 6) == 8
        visual, limit = at(found, "limited", "visual"), at(found, "limited", "limit")
        assert round(limit[1] - bottom(visual), 6) == 32
        assert round(at(found, "limited", "footer")[1] - bottom(limit), 6) == 32


@pytest.mark.parametrize("size", ["desktop", "projector"])
def test_the_neutral_brand_giving_the_token_no_value_draws_as_before(
    drawn: Mapping[str, Any], size: str
) -> None:
    assert drawn["unvalued"][size] == drawn["before"][size]


def test_a_brand_that_gives_no_size_and_no_value_draws_as_before(tmp_path: Path) -> None:
    shipped = deck_project(tmp_path / "shipped", brand="test-brand")
    before = deck_project(tmp_path / "before", brand="test-brand")
    with_one_margin(before)
    [(_, ours)] = scenes(shipped).items()
    [(_, theirs)] = scenes(before).items()
    assert frames(ours) == frames(theirs)
    assert at(frames(ours), "claim", "title")[1] == SIDE


# --- a picture that asks for more ---------------------------------------------------------------


def short_of(result: Any) -> list[tuple[str, str]]:
    return [(f.where, f.message) for f in result.findings if f.code == "gets-less"]


def test_a_picture_that_asks_for_more_than_a_projector_s_slide_gives_is_reported(
    tmp_path: Path,
) -> None:
    """The picture that asks for 448 px gets the 458 px a slide with a lead and a footer
    now gives on a projector, more than the 394 px it gave before, and the one that asks for
    480 px is reported (DEC-005 point 14)."""
    slides = [
        {**SLIDES[1], "id": "fits"},
        {**SLIDES[1], "id": "over", "visual": {"use": "piece/over"}},
    ]
    root = deck_project(tmp_path / "now", sizes=("projector",), slides=slides)
    [(_, result)] = scenes(root).items()
    assert short_of(result) == [
        (
            "deck/slides[over]/visual",
            "deck/slides[over]/visual gets 458.0 px of height and asks for 480.0",
        )
    ]
    before = deck_project(tmp_path / "before", sizes=("projector",), slides=slides)
    without_the_token(before)
    [(_, was)] = scenes(before).items()
    assert [where for where, _ in short_of(was)] == [
        "deck/slides[fits]/visual",
        "deck/slides[over]/visual",
    ]
