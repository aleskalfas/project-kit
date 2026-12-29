"""visual-communication: a brand that states its top's width at a size, the same as at the
default or not, draws no `size-width` finding there, and one that says nothing of it does
(DEC-022 points 3 and 8)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import load
from tests.visual_communication_project import (
    FIXTURES,
    bound,
    copy_library,
    giving_own_axis,
    hold_shipped,
    project,
    version_folder,
    write,
    write_list,
    write_piece,
    yaml_text,
)

_, checks = load("visual-communication", "check.py", "checks")

SIZED_BRAND = FIXTURES / "libraries" / "test-brand" / "1.1.0"
#: The width the test brand's base file gives a slide.
SLIDE = 1280
PROJECTOR = "device.projector"
UNRELEASED = {"source": {"kind": "project"}, "versions": {"1.1.0": {"released": False}}}


def dimension(value: int | str) -> dict[str, Any]:
    """A dimension token of `value`: a length in px, or an alias."""
    given = value if isinstance(value, str) else {"value": value, "unit": "px"}
    return {"$type": "dimension", "$value": given}


#: What a projector's file gives where it says nothing of the slide's width.
SILENT = {"space": {"3": dimension(12)}}


def giving(folder: Path, name: str, tokens: Mapping[str, Any]) -> list[dict[str, str]]:
    """The sources of a Resolver document that name the token file `name` of the brand's
    version `folder`, written to give `tokens`."""
    write(folder / "tokens" / f"{name}.tokens.json", json.dumps(tokens))
    return [{"$ref": f"tokens/{name}.tokens.json"}]


def changed(path: Path, **fields: Any) -> None:
    """The YAML file at `path`, given `fields`."""
    data = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    write(path, yaml_text({**data, **fields}))


def talk(root: Path, projector: Mapping[str, Any], **piece: Any) -> Path:
    """A location with a deck, `talk`, drawn on a projector under the test brand, whose
    projector's file gives `projector`. Returns the brand's version folder."""
    brand = copy_library(root, SIZED_BRAND, "test-brand", "1.1.0")
    path = next(brand.glob("*.resolver.json"))
    resolver = json.loads(path.read_text(encoding="utf-8"))
    contexts = resolver["modifiers"]["device"]["contexts"]
    contexts["projector"] = giving(brand, "projector", projector)
    write(path, json.dumps(resolver))
    write_list(root, {"test-brand": UNRELEASED})
    built = {name: hold_shipped(root, name).version for name in ("foundations", "starter")}
    fields = {"top": "foundations/deck", "modes": {"device": ["projector"]}, **piece}
    lock = {**built, "test-brand": "1.1.0", **fields.pop("lock", {})}
    write_piece(root, "talk", lock=lock, **fields)
    card = {"use": "starter/card", "head": "A card"}
    slide = {"id": "a", "layout": "slide", "title": "A talk", "visual": card}
    write(
        root / "visual/pieces/talk/content.en.yaml",
        yaml_text(bound("content", slides=[slide])),
    )
    return brand


def found(root: Path) -> list[Any]:
    """The `size-width` findings of the location's check."""
    report = checks.check(root)
    broken = {"formula-unreadable", "component-shape"}
    assert [f for f, level in report.judged if level == "fails" or f.code in broken] == []
    return [finding for finding, _ in report.judged if finding.code == checks.SIZE_WIDTH]


def keys_of(findings: list[Any]) -> list[str]:
    """The key each finding opens with."""
    return [finding.message.split("`")[1] for finding in findings]


def component(root: Path, name: str) -> tuple[Path, dict[str, Any]]:
    """The file of the foundations' component `name` in the location, and what it holds."""
    folder = root / "visual" / "libraries" / "standard" / "foundations"
    (path,) = folder.glob(f"*/components/{name}.yaml")
    return path, YAML(typ="safe").load(path.read_text(encoding="utf-8"))


# --- the acceptance criteria --------------------------------------------------------------------


def test_a_brand_that_says_nothing_of_a_projectors_width_draws_the_warning(
    tmp_path: Path,
) -> None:
    """And its fix tells the reader that stating the width is a way out."""
    root = project(tmp_path)
    talk(root, SILENT)
    (finding,) = found(root)
    assert keys_of([finding]) == [PROJECTOR]
    assert f"the top is {SLIDE} px wide" in finding.message
    assert "foundations/" not in finding.message + finding.fix
    assert "the default's own where that width is meant" in finding.fix


@pytest.mark.parametrize(
    "projector",
    [
        {"size": {"slide": dimension(SLIDE)}},
        {"size": {"slide": dimension("{width.room}")}, "width": {"room": dimension(SLIDE)}},
    ],
    ids=["value", "alias"],
)
def test_a_brand_that_states_a_projectors_width_as_the_desktops_draws_none(
    tmp_path: Path, projector: dict[str, Any]
) -> None:
    root = project(tmp_path)
    talk(root, projector)
    assert found(root) == []


# --- what states a width ------------------------------------------------------------------------


@pytest.mark.parametrize("states", [True, False])
def test_a_width_aliasing_a_token_is_stated_where_the_size_gives_that_token(
    tmp_path: Path, states: bool
) -> None:
    """The brand's base file aliases the slide's width to a token of the brand's own."""
    room = {"width": {"room": dimension(SLIDE)}}
    root = project(tmp_path)
    brand = talk(root, room if states else SILENT)
    base = brand / "tokens" / "base.tokens.json"
    tokens = json.loads(base.read_text(encoding="utf-8"))
    tokens["size"]["slide"] = dimension("{width.room}")
    write(base, json.dumps({**tokens, **room}))
    assert keys_of(found(root)) == ([] if states else [PROJECTOR])


@pytest.mark.parametrize(
    "own,warned",
    [
        (SILENT, False),
        ({"size": {"slide": dimension(1440)}}, True),
    ],
    ids=["inherits", "gives one width at every size"],
)
def test_a_brand_built_on_another_inherits_the_width_its_base_states(
    tmp_path: Path, own: dict[str, Any], warned: bool
) -> None:
    """A width the brand gives in a file every size reads replaces what its base stated."""
    root = project(tmp_path)
    base = talk(
        root,
        {"size": {"slide": dimension(SLIDE)}},
        brand="test-edition",
        lock={"test-edition": "1.1.0"},
    )
    changed(base / "library.yaml", open=["space", "size"])
    folder = version_folder(root, "test-edition", "1.1.0")
    resolver = {
        "version": "2025.10",
        "name": "test-edition",
        "sets": {"base": {"sources": giving(folder, "base", own)}},
        "modifiers": {},
        "resolutionOrder": [{"$ref": "#/sets/base"}],
    }
    write(folder / "test-edition.resolver.json", json.dumps(resolver))
    library = bound(
        "library",
        name="test-edition",
        version="1.1.0",
        kind="brand",
        dtcg="2025.10",
        resolver="test-edition.resolver.json",
        open=[],
    )
    library["needs-release"] = "0.1.0"
    library["builds-on"] = [
        {"name": "foundations", "major": 1},
        {"name": "test-brand", "major": 1, "base": True},
    ]
    write(folder / "library.yaml", yaml_text(library))
    write_list(root, {name: UNRELEASED for name in ("test-brand", "test-edition")})
    for name in ("foundations", "starter"):
        hold_shipped(root, name)
    assert keys_of(found(root)) == ([PROJECTOR] if warned else [])


def test_a_mode_of_any_size_axis_a_key_holds_states_the_width(tmp_path: Path) -> None:
    """The brand's own size axis `own-density` states the width at `compact`, and `device` says
    nothing of it, so only the projector alone draws the warning."""
    root = project(tmp_path)
    modes = {"device": ["projector"], "own-density": ["roomy", "compact"]}
    brand = talk(root, SILENT, modes=modes)
    giving_own_axis(brand, "own-density", "size")
    path = next(brand.glob("*.resolver.json"))
    resolver = json.loads(path.read_text(encoding="utf-8"))
    compact = giving(brand, "narrow", {"size": {"slide": dimension(SLIDE)}})
    resolver["modifiers"]["own-density"]["contexts"]["compact"] = compact
    write(path, json.dumps(resolver))
    assert keys_of(found(root)) == [PROJECTOR]


@pytest.mark.parametrize(
    "width,wide,warned",
    [
        ("=wide", "=@size.slide", False),
        ("=@size.slide + wide", "=@space.4", True),
        ({"by": ":device", "desktop": "=@size.site", "projector": "=@size.slide"}, "=0", False),
    ],
    ids=["a named value", "one of two roles", "a switch by the size"],
)
def test_a_width_is_stated_where_each_role_its_formula_reads_is(
    tmp_path: Path, width: Any, wide: str, warned: bool
) -> None:
    """The deck asks for the width `width`, which may read its named value `wide`, and the
    projector's file gives `size.slide` alone, 1440 px, as wide as the test brand's site."""
    root = project(tmp_path)
    talk(root, {"size": {"slide": dimension(1440 if isinstance(width, dict) else SLIDE)}})
    path, deck = component(root, "deck")
    changed(
        path,
        preferred={**deck["preferred"], "width": width},
        values={**deck["values"], "wide": wide},
    )
    assert keys_of(found(root)) == ([PROJECTOR] if warned else [])


def test_a_width_that_reads_a_part_is_no_brands_to_state(tmp_path: Path) -> None:
    """The figure is as wide as its part `body`, whose width reads `size.figure`, which the
    projector's file gives."""
    root = project(tmp_path)
    talk(root, {"size": {"figure": dimension(960)}}, top="foundations/figure")
    body = {"use": "starter/card", "head": "A card"}
    write(root / "visual/pieces/talk/content.en.yaml", yaml_text(bound("content", body=body)))
    assert found(root) == []
    path, figure = component(root, "figure")
    figure["parts"]["body"]["width"] = "=@size.figure"
    changed(
        path,
        preferred={**figure["preferred"], "width": "=body.width"},
        parts=figure["parts"],
    )
    assert keys_of(found(root)) == [PROJECTOR]
