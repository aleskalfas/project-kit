"""The neutral brand, the brand the capability ships to start from (visual-communication
DEC-004, Implications). `pkit visual add neutral` copies and lists it. It names the
foundations alone, so it draws the starter at its defaults (DEC-008, Implications), and it
holds no component, so each top draws its own layouts (DEC-009, Implications). It gives
every shared role a value in every combination of its axes, and every pair the foundations
and the starter declare reaches its level there. So do the shared text roles and each
family's text on every fill a component lays them on, beyond the pairs declared. It sets a
page's title larger than its heading, and the lead larger than its body, in every
combination, and gives the deck's lead no value, so it takes the lead (DEC-072 point 3). It
gives an order's two ends values of its own, its text keeping 5 to 1 on each, and the
starter's components, drawn on its steps, fall below their contrast only where the
starter's README says (DEC-032 points 2 and 8). In light and dark its fills carry gradients
and it gives a box a soft shadow, and at high contrast every fill is plain and no shadow
shows (DEC-095 point 5, DEC-098 point 2). The starter's reference renders, drawn under it,
pass the check, and each of their texts reaches its contrast as drawn in every combination
(DEC-004 point 8). Its fonts and their licences are the files their upstream
releases ship, unchanged, and each weight its typography roles use is a family of its own,
whose file has that weight (DEC-012 point 4, "A weight's own file").

The reference renders are the pieces under `tests/fixtures/visual-communication/starter/`,
pinned here with the neutral brand in place of the test brand. Run in this process
(`tests/in_process.py`); it starts no `pkit`."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import shutil
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest
from fontTools.ttLib import TTFont

from tests import test_visual_communication_starter as starter
from tests.in_process import load, run_main
from tests.visual_communication_project import (
    CAPABILITY,
    FIXTURES,
    FOUNDATIONS,
    GRADIENT_KEYS,
    TEST_NOTATION,
    bound,
    copy_library,
    hold_shipped,
    importable,
    locked_at,
    project,
    taken,
    version_folder,
    write_list,
    yaml_text,
)

add, checks, colour_steps, gradient_contrast, gradients, keys, pl, reading, tokens = load(
    "visual-communication",
    "add.py",
    "checks",
    "colour_steps",
    "gradient_contrast",
    "gradients",
    "keys",
    "pipeline",
    "reading",
    "tokens",
)

NEUTRAL = CAPABILITY / "libraries" / "neutral"
STARTER = CAPABILITY / "libraries" / "starter"
PIECES = FIXTURES / "starter" / "pieces"
UNRELEASED = {"1.0.0": {"released": False}}

#: The hash of each file of `fonts/`, as it lies in the release that ships it: tag
#: `2.020R-ro/1.075R-it` of adobe-fonts/source-sans, and `2.038R-ro/1.058R-it/1.018R-VAR` of
#: adobe-fonts/source-code-pro, whose licence that tag names `LICENSE.md`.
UNCHANGED = {
    "LICENSE-Source-Code-Pro.txt": (
        "1036668c56392d012c81aa1c84cd8aacea3e767c52190f789d14857b3d0a5765"
    ),
    "LICENSE-Source-Sans-Pro.txt": (
        "653aaf9819e33cf1e2b3523c5d4d6c3dae925d770cb4563030f96655321ca2e9"
    ),
    "SourceCodePro-Regular.ttf": (
        "f144137f557805c7327fc4b14d1d730f6e1822e0124170251ff1bcd723a693f1"
    ),
    "SourceSansPro-Regular.otf": (
        "6b096b47206d8f78a2c49af2f2ae46b35d93b0e3cf105a9febef59144aa2eae2"
    ),
    "SourceSansPro-Semibold.otf": (
        "ee3ba5c88400b22b880d85202ce82143dc5e19861bf7880b7f4c32d4263e96d5"
    ),
}
#: The licence that covers each font file.
LICENCE_OF = {
    "SourceCodePro-Regular.ttf": "LICENSE-Source-Code-Pro.txt",
    "SourceSansPro-Regular.otf": "LICENSE-Source-Sans-Pro.txt",
    "SourceSansPro-Semibold.otf": "LICENSE-Source-Sans-Pro.txt",
}


def read(path: Path) -> Any:
    return reading.read_yaml(path)


def files_of(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


@pytest.fixture(scope="module")
def brand(location: Path) -> Any:
    """The neutral brand being built, resolved with the foundations and the starter being
    built, each read from its copy in `location`, whose folder names its version as a lock
    does: so the brand names the foundations by their major, and gives their deck's tokens
    values (DEC-008 point 4, DEC-035 point 7)."""
    held = {
        name: version_folder(location, name, taken(name, being_built=True).version)
        for name in ("foundations", "starter", "neutral")
    }
    scope = tokens.read_scope({name: held[name] for name in ("foundations", "starter")})
    return tokens.read_brand(held["neutral"], scope)


# --- the copy, and what it names --------------------------------------------------------------


def test_add_copies_it_whole_and_lists_it_shipped(tmp_path: Path) -> None:
    """What the capability ships by default, as the tree holds it: the newest released
    version, with its record's entry, or the version being built where none is released."""
    ships = taken("neutral")
    root = project(tmp_path)
    added = run_main(add, "neutral", cwd=root)
    assert added.returncode == 0, added.stderr
    copy = root / "visual" / "libraries" / "standard/brand" / ships.version
    assert files_of(copy) == files_of(ships.folder)
    listed = read(root / "visual" / "libraries" / "libraries.yaml")
    versions = {ships.version: ships.entry}
    assert listed == bound(
        "libraries", libraries={"neutral": {"source": {"kind": "shipped"}, "versions": versions}}
    )


def test_it_names_the_foundations_alone_opens_no_role_and_holds_no_component() -> None:
    library = read(NEUTRAL / "library.yaml")
    assert library["builds-on"] == [{"name": "foundations", "major": 1}]
    assert library["open"] == []
    assert not (NEUTRAL / "components").exists()


# --- its values -------------------------------------------------------------------------------


def test_it_gives_every_shared_role_but_its_logo_a_value_in_every_combination(
    brand: Any,
) -> None:
    """It gives `picture.logo` no value, which no brand owes, so it does not export it, and
    its version states so (DEC-025 points 4 and 9). No brand owes `stroke.shadow` one either
    (DEC-098 point 2), and the one it gives is held below."""
    shared = {
        role: declared
        for role, declared in read(FOUNDATIONS / "roles.yaml")["roles"].items()
        if declared["type"] not in tokens.UNOWED
    }
    assert brand.findings == ()
    assert len(brand.combinations()) == math.prod(len(a.modes) for a in brand.axes.values())
    assert set(shared) <= set(brand.roles)
    assert "picture.logo" not in brand.roles
    assert [(f.code, f.where) for f in brand.facts] == [("picture-role-unvalued", "picture.logo")]
    for role, combination in itertools.product(shared, brand.combinations()):
        assert brand.resolve(role, combination) is not None, (role, combination)


def test_it_draws_the_starter_at_its_defaults(brand: Any) -> None:
    own = read(STARTER / "roles.yaml")["roles"]
    assert not brand.chain_reaches("starter")
    assert set(own).isdisjoint(brand.roles)
    for role, declared in own.items():
        default = str(declared["default"]).strip("{}")
        for combination in brand.combinations():
            assert brand.resolve(role, combination) == brand.resolve(default, combination), role


def test_a_strong_type_is_the_bodys_size_and_line_height_in_a_heavier_weight(brand: Any) -> None:
    """So a strong run keeps the line it lies in (`files.md`, *The foundations*)."""
    body, strong = brand.resolve("type.body", {}), brand.resolve("type.strong", {})
    assert strong["fontSize"] == body["fontSize"]
    assert strong["lineHeight"] == body["lineHeight"]
    assert strong["fontWeight"] > body["fontWeight"]


def test_a_pages_title_is_set_larger_than_its_heading_in_every_combination(brand: Any) -> None:
    """So the starter's `title`, at its defaults, draws a page's head apart from the heads of
    the page's parts, set in the heading, on every size the brand gives, a projector's among
    them, and in every mode (`files.md`, *The neutral brand*; visual-communication DEC-068
    point 3)."""
    assert brand.combinations()
    for combination in brand.combinations():
        title = brand.resolve("type.title", combination)
        heading = brand.resolve("type.heading", combination)
        assert title["fontSize"]["unit"] == heading["fontSize"]["unit"], combination
        assert title["fontSize"]["value"] > heading["fontSize"]["value"], combination
        assert title["fontWeight"] >= heading["fontWeight"], combination


def test_the_lead_is_set_larger_than_the_body_in_every_combination(brand: Any) -> None:
    """Running text read before the body, in the body's family and weight and larger than
    it, on every size the brand gives, a projector's among them, and in every mode, so it
    stands out from the body and still reads as running text (`files.md`, *The neutral
    brand*; visual-communication DEC-072, Implications)."""
    assert brand.combinations()
    for combination in brand.combinations():
        lead = brand.resolve("type.lead", combination)
        body = brand.resolve("type.body", combination)
        assert lead["fontFamily"] == body["fontFamily"], combination
        assert lead["fontWeight"] == body["fontWeight"], combination
        assert lead["fontSize"]["unit"] == body["fontSize"]["unit"], combination
        assert lead["fontSize"]["value"] > body["fontSize"]["value"], combination


def test_the_decks_lead_takes_the_lead_and_its_title_the_value_the_brand_gives_it(
    brand: Any,
) -> None:
    """A value of its own for the deck's lead, pointed at the lead, would only repeat the
    token's default, so the brand gives none: a slide's lead and the cover's subtitle take
    the type a piece's own running text read before the body takes, in every combination
    (visual-communication DEC-072 point 3). It still gives the deck's title a value."""
    lead, title = "component.foundations.deck.lead", "component.foundations.deck.title"
    assert lead not in brand.roles
    assert title in brand.roles
    for combination in brand.combinations():
        assert brand.resolve(lead, combination) == brand.resolve("type.lead", combination)


# --- its light and depth ----------------------------------------------------------------------

SHADOW = "stroke.shadow"


def at_contrast(brand: Any, mode: str) -> list[dict[str, str]]:
    """Each combination of the brand's axes at the contrast `mode`."""
    found = [each for each in brand.combinations() if each["contrast"] == mode]
    assert found
    return found


def light_of(combination: Mapping[str, str]) -> dict[str, str]:
    """`combination` in the light scheme."""
    return {**combination, "colour-scheme": "light"}


def shadow_colours(brand: Any, combination: Mapping[str, str]) -> list[Mapping[str, Any]]:
    """The colour of each layer of the brand's shadow in `combination`."""
    return [layer["color"] for layer in brand.shadows_at(combination)[SHADOW]]


def test_its_ground_surfaces_families_and_order_carry_gradients_in_light_and_dark(
    brand: Any,
) -> None:
    """At standard contrast, on every size the brand gives. An order takes its gradient from
    either end, since a step mixes the two (DEC-095 point 4). Dark gives each its own, since a
    mode that left one out would keep light's (DEC-095 point 5)."""
    for combination in at_contrast(brand, "standard"):
        plain = [role for role in grounds(brand) if not brand.gradients_of(role, combination)]
        assert plain == [], combination
        ends = [brand.gradients_of(ORDER[end], combination) for end in ("first", "last")]
        assert any(ends), combination
        if combination["colour-scheme"] == "dark":
            for role in grounds(brand):
                lit = brand.gradients_of(role, light_of(combination))
                assert brand.gradients_of(role, combination) != lit, (role, combination)


def test_no_colour_carries_a_gradient_at_high_contrast(brand: Any) -> None:
    for combination, role in itertools.product(at_contrast(brand, "high"), brand.valued):
        assert not brand.gradients_of(role, combination), (role, combination)


def test_its_shadow_shows_in_light_and_dark_and_is_see_through_at_high_contrast(
    brand: Any,
) -> None:
    """A mode may not take a shadow away, so high contrast makes each of its layers see-through
    (DEC-098 point 2)."""
    for combination in at_contrast(brand, "standard"):
        assert any(colour["alpha"] > 0 for colour in shadow_colours(brand, combination))
    for combination in at_contrast(brand, "high"):
        assert {colour["alpha"] for colour in shadow_colours(brand, combination)} == {0}


def test_every_size_keeps_the_dark_shadow_in_dark(brand: Any) -> None:
    """A dark slide on a projector casts dark's shadow, never light's: dark changes the private
    colours the shadow's layers alias, so no size's file brings light's back (`files.md`,
    *Shadows*)."""
    dark = shadow_colours(brand, {"colour-scheme": "dark"})
    assert dark != shadow_colours(brand, {})
    sizes = brand.axes["device"].modes
    assert "projector" in sizes
    for size in sizes:
        combination = {"colour-scheme": "dark", "device": size}
        assert shadow_colours(brand, combination) == dark, size


def test_a_card_is_filled_otherwise_than_the_group_that_holds_it(brand: Any) -> None:
    """A card is filled with the surface and a group with the neutral family's fill, so in light
    and dark the card stands out from the group by its fill, in its plain colour and in its
    gradient. At high contrast a line as strong as the text sets each apart."""
    card, group = "surface", brand.scope.families["neutral"]
    for combination in at_contrast(brand, "standard"):
        fill = group["fill"]
        assert brand.resolve(card, combination) != brand.resolve(fill, combination), combination
        lit = brand.gradients_of(fill, combination)
        assert brand.gradients_of(card, combination) != lit, combination
    for combination in at_contrast(brand, "high"):
        text = brand.resolve("text-primary", combination)
        edges = {"line", group["line"]}
        assert all(brand.resolve(edge, combination) == text for edge in edges), combination


def given_light(token: Mapping[str, Any]) -> bool:
    """Whether a token of a brand's file gives a gradient, a shadow or a see-through colour."""
    value = token["$value"]
    see_through = isinstance(value, dict) and value.get("alpha", 1) < 1
    beside = token.get("$extensions", {}).get(tokens.EXTENSION, {})
    lit = any(key in beside for key in GRADIENT_KEYS)
    return see_through or lit or token.get("$type") == "shadow"


def tokens_in(tree: Mapping[str, Any], path: str = "") -> Iterator[tuple[str, Mapping[str, Any]]]:
    """Each token of a token file, by its path."""
    for name, held in tree.items():
        if not name.startswith("$") and isinstance(held, dict):
            if "$value" in held:
                yield f"{path}{name}", held
            else:
                yield from tokens_in(held, f"{path}{name}.")


def test_each_gradient_shadow_and_see_through_colour_gives_its_reason() -> None:
    found = [
        (f"{file.name}: {path}", str(token.get("$description", "")).strip())
        for file in sorted((NEUTRAL / "tokens").glob("*.tokens.json"))
        for path, token in tokens_in(read_json(file))
        if given_light(token)
    ]
    assert found
    assert [where for where, reason in found if not reason] == []


# --- its contrast -----------------------------------------------------------------------------


def contrast(brand: Any, ink: str, ground: str, combination: Mapping[str, str]) -> float:
    return tokens.contrast_ratio(
        brand.resolve(ink, combination), brand.resolve(ground, combination)
    )


def weakest_contrast(brand: Any, ink: str, ground: str, combination: Mapping[str, str]) -> float:
    """The contrast of `ink` on `ground` where it is least: on the ground's plain colour, and on
    each colour its gradient runs through."""
    plain = contrast(brand, ink, ground, combination)
    lit = brand.gradients_of(ground, combination).get(gradients.FILL)
    if lit is None:
        return plain
    weakest, _ = gradient_contrast.contrast_over(brand.resolve(ink, combination), lit)
    return min(plain, weakest)


def grounds(brand: Any) -> list[str]:
    """Each fill a component lays what it draws on: the background, the surface, and the
    fill of each colour family."""
    return ["background", "surface", *(family["fill"] for family in brand.scope.families.values())]


def test_each_pair_declared_reaches_its_level_in_every_combination(brand: Any) -> None:
    """Every pair of the foundations and of the starter, whose own roles lie at their
    defaults under the brand."""
    assert brand.scope.pairs
    below = [
        (pair.text, pair.under, combination, round(ratio, 2))
        for pair in brand.scope.pairs
        for combination in brand.combinations()
        if (ratio := contrast(brand, pair.text, pair.under, combination)) < pair.minimum
    ]
    assert below == []


def test_high_contrast_lowers_no_pair_declared(brand: Any) -> None:
    for pair, scheme in itertools.product(brand.scope.pairs, ("light", "dark")):
        standard = {"colour-scheme": scheme, "contrast": "standard"}
        high = {"colour-scheme": scheme, "contrast": "high"}
        assert contrast(brand, pair.text, pair.under, high) >= contrast(
            brand, pair.text, pair.under, standard
        ), (pair.text, pair.under, scheme)


@pytest.mark.parametrize("ink", ["text-primary", "text-secondary", "accent"])
def test_a_shared_text_role_reaches_the_level_of_text_on_every_ground(brand: Any, ink: str) -> None:
    """No pair declares these, yet a concept gives a code block any family's fill, under
    its prompts and comments in the secondary text and its commands in the accent. The
    reference renders do not draw each of those fills."""
    below = [
        (ground, combination, round(ratio, 2))
        for ground in grounds(brand)
        for combination in brand.combinations()
        if (ratio := weakest_contrast(brand, ink, ground, combination)) < tokens.LEVELS["text"]
    ]
    assert below == []


#: The foundations' declaration of an order's roles (DEC-032 point 1): which role is each
#: end, the text on every step, and the page's ground.
ORDER = read(FOUNDATIONS / "roles.yaml")["order"]
#: The least contrast its order's text keeps on each end, and the least its last end keeps
#: from the page's ground, as its tokens' descriptions give them.
TEXT_ON_ENDS = 5.0
OFF_THE_PAGE = 1.35


def test_it_gives_an_orders_ends_values_of_their_own_and_its_text_the_primary_text(
    brand: Any,
) -> None:
    """So the steps of an order differ in each combination, where at the defaults every step
    is the neutral family's fill (DEC-032 point 1)."""
    for combination in brand.combinations():
        first = brand.resolve(ORDER["first"], combination)
        last = brand.resolve(ORDER["last"], combination)
        neutral = brand.resolve("family.neutral.fill", combination)
        assert first != last and neutral not in (first, last), combination
        text = brand.resolve(ORDER["text"], combination)
        assert text == brand.resolve("text-primary", combination), combination


def test_its_orders_text_holds_its_margin_on_each_end_and_its_last_end_stands_off_the_page(
    brand: Any,
) -> None:
    """Beyond the pairs and the two rules the check judges (DEC-004 point 8): the text keeps
    5 to 1 on each end, so every step between keeps it, and the last end stands apart from
    the page's ground, so a level on it shows its shape with no edge."""
    for combination in brand.combinations():
        for end in ("first", "last"):
            on_end = weakest_contrast(brand, ORDER["text"], ORDER[end], combination)
            assert on_end >= TEXT_ON_ENDS, (end, combination, round(on_end, 2))
        off = weakest_contrast(brand, ORDER["last"], ORDER["ground"], combination)
        assert off >= OFF_THE_PAGE, (combination, round(off, 2))


def test_its_orders_text_reaches_the_level_of_text_on_every_ground(brand: Any) -> None:
    """So a part painted in the order's text over a fill outside its family, such as a
    card's text on the surface, keeps its contrast under it (DEC-032 point 8)."""
    below = [
        (ground, combination, round(ratio, 2))
        for ground in grounds(brand)
        for combination in brand.combinations()
        if (ratio := weakest_contrast(brand, ORDER["text"], ground, combination))
        < tokens.LEVELS["text"]
    ]
    assert below == []


def test_each_familys_text_reaches_the_level_of_marks_on_every_ground(brand: Any) -> None:
    """A connector's line takes its family's text, and may lie on the background or on
    another family's fill, which no pair declares."""
    below = [
        (family["text"], ground, combination, round(ratio, 2))
        for family in brand.scope.families.values()
        for ground in grounds(brand)
        for combination in brand.combinations()
        if (ratio := weakest_contrast(brand, family["text"], ground, combination))
        < tokens.LEVELS["marks"]
    ]
    assert below == []


# --- the starter's reference renders ----------------------------------------------------------


def pinned_with_neutral(folder: Path) -> None:
    """The reference piece in `folder`, its brand and its lock moved to the neutral brand."""
    path = folder / "piece.yaml"
    piece = read(path)
    lock = dict(piece["lock"])
    lock["neutral"] = lock.pop("test-brand")
    path.write_text(yaml_text({**piece, "brand": "neutral", "lock": lock}), encoding="utf-8")


@pytest.fixture(scope="module")
def location(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A location that holds the foundations, the starter and the neutral brand being built
    as the capability ships them, the released version of their number where it is
    released, the test notation, and the starter's reference pieces, each locked at the
    versions being built."""
    return reference_location(project(tmp_path_factory.mktemp("neutral")))


def reference_location(root: Path) -> Path:
    """The location of `location`, laid out in the project at `root`."""
    copy_library(root, TEST_NOTATION, "test-notation", "1.0.0")
    write_list(root, {"test-notation": {"source": {"kind": "project"}, "versions": UNRELEASED}})
    built = {
        name: hold_shipped(root, name).version for name in ("foundations", "starter", "neutral")
    }
    shutil.copytree(PIECES, root / "visual" / "pieces")
    for folder in (root / "visual" / "pieces").iterdir():
        pinned_with_neutral(folder)
        locked_at(folder, built)
    return root


@pytest.fixture(scope="module")
def drawn(location: Path) -> dict[str, Any]:
    """Each reference piece as the engine draws it, by the piece's name."""
    projects = {}
    for folder in sorted(PIECES.iterdir()):
        piece = pl.read_piece(location, "visual", folder.name)
        projects[folder.name] = pl.Project(piece, piece.lock, pl.Held(location, "visual"))
    return projects


def colours_of(piece: Any) -> dict[str, Mapping[str, Any]]:
    """Each colour role of a piece as the engine draws it, with its value in each key and its
    gradients beside it."""
    return piece.colours()


def below_as_drawn(
    piece: Any, scene: Mapping[str, Any], colours: Mapping[str, Any], served: list[str]
) -> list[Any]:
    """What the check of contrast finds in `scene`, of the piece `piece`, painted in `colours`:
    over a gradient, it measures each text on its letters' outlines (DEC-095 point 6)."""
    faces = checks.Faces(piece.env.font_file)
    return checks.drawn_contrast(scene, with_steps(scene, colours, served), served, faces)


def scenes_of(piece: Any) -> Iterator[tuple[list[str], Mapping[str, Any]]]:
    """The scene of a piece in each of its languages and at each of its sizes, with the keys
    it is drawn in: each combination of the piece's modes at that size."""
    for _, result in piece.scenes(facts=piece.piece.stand_ins):
        assert result.findings == []
        size = result.scene.size_key
        yield [key for key in piece.keys if piece.size_key(key) == size], result.scene.to_dict()


def with_steps(
    scene: Mapping[str, Any], colours: Mapping[str, Any], served: list[str]
) -> dict[str, Any]:
    """The colours of a piece, `colours`, and the value of each step of an order `scene`
    paints in each combination `served` names, which comes with the scene, never from the
    document of values (DEC-032 point 5): what the check measures the scene's texts with."""
    return {**colours, **colour_steps.values_by_key(scene, colours, served)}


def texts(element: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    """Each text within `element` that lays out lines."""
    if element.get("type") == "text" and element.get("lines"):
        yield element
    for child in element.get("children", []):
        yield from texts(child)


def test_every_reference_render_passes_the_check_under_it(location: Path) -> None:
    """The brand's version states, once, that it gives `picture.logo` no value, and no
    piece states it (DEC-025 point 9). Beside it, the pieces ask for attention on the
    concepts that map no sign, and on the places the checks of boxes name, as under the test
    brand."""
    report = checks.check(location)
    found = [
        (level, finding.code, finding.file, finding.where)
        for finding, level in report.judged
        if finding.code not in starter.APART
    ]
    built = taken("neutral", being_built=True).version
    assert found == [
        (
            "fact",
            "picture-role-unvalued",
            f"visual/libraries/standard/brand/{built}/",
            "picture.logo",
        )
    ]
    assert starter.on_signs(report.judged) == starter.UNSIGNED
    assert starter.unmeasured(report.judged) == starter.no_medium(starter.COMPONENTS)
    assert starter.box_levels(report.judged) <= {"attention"}
    assert not report.failed()


#: The neutral brand's version being built.
BUILT_BRAND = taken("neutral", being_built=True).version
#: The neutral brand's release the comparison of the foundations draws on their release 1.0.0.
RELEASED_BRAND = taken("neutral").version
#: The reference piece the tests of that comparison draw: one piece shows what it tells apart.
COMPARED = "card"
#: The roles the foundations being built add to their release 1.0.0 that the brand being
#: built gives values of its own, beyond what their defaults alias: the length of a line, an
#: order's two ends (DEC-032 point 1) and the type of a page's title. Its order's text is its
#: primary text, as the neutral family's is.
GIVEN = ["size.line", "family.order.first", "family.order.last", "type.title"]
#: The roles the foundations being built add that the brand being built gives a value of its
#: own, and that a component of theirs reads where their release read another role, each by
#: that role: the lead, which their deck's lead takes by default, where their release draws
#: it in the body (DEC-072 point 3). A comparison takes each back to that role, since the
#: value is a change of the brand's look.
TAKEN_BACK = {"type.lead": "type.body"}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def taken_back(built: Any, released: Any) -> Any:
    """The tree of tokens `built`, each token the tree `released` holds at its path taken back
    to the one `released` holds there, and each token `released` alone holds added."""
    if not isinstance(built, dict) or not isinstance(released, dict) or "$value" in released:
        return released
    return {**built, **{key: taken_back(built.get(key), each) for key, each in released.items()}}


def with_the_releases_look(root: Path) -> None:
    """The copy of the neutral brand being built in the location at `root`, each token its
    release gives taken back to the value it gives there, in each token file of that
    release, and the lead taken back to the body (`TAKEN_BACK`): so a comparison with the
    release finds what the version being built adds, such as its sizes, and not a change
    of its look, which breaks nothing (DEC-003 point 6)."""
    built = version_folder(root, "neutral", BUILT_BRAND)
    released = version_folder(root, "neutral", RELEASED_BRAND)
    for path in sorted((released / "tokens").glob("*.tokens.json")):
        target = built / "tokens" / path.name
        assert target.is_file(), f"the version being built holds no {path.name}"
        target.write_text(
            json.dumps(taken_back(read_json(target), read_json(path))), encoding="utf-8"
        )
    for path in sorted((built / "tokens").glob("*.tokens.json")):
        tree = read_json(path)
        for role, aliased in TAKEN_BACK.items():
            group, name = role.split(".")
            if name in tree.get(group, {}):
                del tree[group][name]
            if path.name == "base.tokens.json":
                tree[group][name] = {"$value": f"{{{aliased}}}"}
        path.write_text(json.dumps(tree), encoding="utf-8")


def comparison_location(root: Path, only: str | None = None) -> Path:
    """The location of `location`, laid out in the project at `root`, holding the reference
    piece `only` alone where it names one, and beside the versions being built the
    releases the comparison of the foundations draws on: the foundations' release 1.0.0,
    the starter's newest release and the neutral brand's `RELEASED_BRAND`. The deck of the
    foundations being built places its parts where their release places them, and draws no
    slide's number (`starter.DECK_PLACES`, `starter.DECK_NUMBER`)."""
    reference_location(root)
    if only is not None:
        for folder in (root / "visual" / "pieces").iterdir():
            if folder.name != only:
                shutil.rmtree(folder)
    hold_shipped(root, "foundations", version="1.0.0")
    hold_shipped(root, "starter", being_built=False)
    starter.with_the_releases_deck_places(root)
    assert hold_shipped(root, "neutral", being_built=False).version == RELEASED_BRAND
    return root


def compared(root: Path) -> dict[str, tuple[Any, Any]]:
    """Each piece of the comparison location at `root` whose component the starter's release
    holds, by name, drawn with that release twice: under the neutral brand being built, its
    look taken back to its release's (`with_the_releases_look`), on the foundations being
    built, as their release would show it (`starter.as_released`), and under the brand's
    release on theirs. Each drawing is a document of values and the previews. The brand
    being built gives `size.line`, which no piece the comparison draws reads, an order's ends,
    which no piece the starter's release draws takes a step of, and the type of a page's
    title, which no component of the starter's release reads (`GIVEN`). Its lead is taken
    back to its body (`TAKEN_BACK`)."""
    with_the_releases_look(root)
    released, built = starter.on_each_foundations(root, brand={"neutral": RELEASED_BRAND}).values()
    return {
        name: ((starter.as_released(values, given=GIVEN), files), released[name])
        for name, (values, files) in built.items()
    }


def test_each_reference_render_draws_on_the_foundations_being_built_as_on_their_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The neutral brand being built gives the sizes of the axis `device`, which the
    foundations being built add to their release 1.0.0, and a piece that names none is
    drawn at the default, `desktop` (DEC-021 points 2 and 9). Their deck places its lead
    and its visual otherwise, stands a page's ends by a margin of its own, and numbers its
    slides, which the comparison takes back (`starter.DECK_PLACES`, `starter.DECK_NUMBER`),
    and
    the brand being built may look otherwise than its release, which the comparison takes
    back too (`with_the_releases_look`). So each reference piece of a component the
    starter's release holds, drawn with that release, draws under it on them as under the
    brand's release 1.0.0 on theirs, byte for byte: each preview, but for the foundations'
    version they name, and its values, but for the role `size.site` they add, which the
    brand gives as wide as its slide on a desktop, `size.line`, which no piece the
    comparison draws reads, those of a run's sign and ground, at its smallest space, an order's,
    whose ends it gives greys of their own and whose text is its neutral family's, the type
    of a page's title, which no component of the starter's release reads, the lead, which
    their deck's lead takes and the comparison takes back to the body, their deck's title,
    which the brand gives on a desktop in the type the deck drew it in before, and the step
    of their deck's margin at a page's ends, which the brand gives a value on a projector
    alone (DEC-082 point 2). The
    starter being built reads roles the foundations' release does not declare,
    and its web parts name the sizes, which that release does not declare either."""
    importable(monkeypatch, starter.svg)
    assert BUILT_BRAND != RELEASED_BRAND
    drawn = compared(comparison_location(project(tmp_path)))
    assert sorted(drawn) == starter.ON_THE_RELEASE
    for name, ((values, files), released) in drawn.items():
        assert files, name
        assert (values, files) == released, name


def test_the_comparison_finds_a_default_size_that_draws_otherwise(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What the comparison guards: a brand being built whose default size, `desktop`, gives
    a body of its own, as large as on a projector, draws a piece that names no size
    otherwise than its release, so the comparison finds it."""
    importable(monkeypatch, starter.svg)
    root = comparison_location(project(tmp_path), only=COMPARED)
    built = version_folder(root, "neutral", BUILT_BRAND)
    body = read_json(built / "tokens" / "projector.tokens.json")["type"]["body"]
    desktop = {"type": {"$type": "typography", "body": body}}
    (built / "tokens" / "desktop.tokens.json").write_text(json.dumps(desktop), encoding="utf-8")
    resolver = read_json(built / "neutral.resolver.json")
    resolver["modifiers"]["device"]["contexts"]["desktop"] = [
        {"$ref": "tokens/desktop.tokens.json"}
    ]
    (built / "neutral.resolver.json").write_text(json.dumps(resolver), encoding="utf-8")
    [(drawn, released)] = compared(root).values()
    assert drawn != released


def test_the_comparison_passes_a_change_of_the_brands_look(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A change of how the brand being built looks breaks nothing (DEC-003 point 6), so the
    comparison passes one: its accent pointed at another hue, and its body set larger."""
    importable(monkeypatch, starter.svg)
    root = comparison_location(project(tmp_path), only=COMPARED)
    built = version_folder(root, "neutral", BUILT_BRAND)
    path = built / "tokens" / "base.tokens.json"
    base = read_json(path)
    base["scheme"]["accent"]["$value"] = "{palette.purple.600}"
    base["type"]["body"]["$value"]["fontSize"]["value"] = 18
    path.write_text(json.dumps(base), encoding="utf-8")
    [(drawn, released)] = compared(root).values()
    assert drawn == released


def test_each_text_of_the_reference_renders_reaches_its_contrast_in_every_combination(
    brand: Any, drawn: Mapping[str, Any]
) -> None:
    """A piece that names no size is drawn at the brand's default size alone, in every
    combination of its other axes (DEC-021 point 2). A web part's piece is drawn at each
    size it names, a desktop, a tablet and a phone, so a field in error and a button that
    cannot be pressed reach theirs in each. The brand's fourth size, a projector, raises
    only the types, and no reference piece names it. A text on a step of an order, as on
    each level of layers, is measured in the step's value (`with_steps`)."""
    measured = 0
    sizes = pl.size_axes(brand.axes)
    every = [keys.key_of(each, brand.axes) for each in brand.combinations()]
    for name, piece in drawn.items():
        named = read(PIECES / name / "piece.yaml").get("modes") or {}
        expected = [
            keys.key_of(each, brand.axes)
            for each in brand.combinations()
            if all(each[axis] in named.get(axis, [sizes[axis].default]) for axis in sizes)
        ]
        assert sizes and len(expected) < len(every), name
        assert sorted(piece.keys) == sorted(expected), name
        colours = colours_of(piece)
        for served, scene in scenes_of(piece):
            assert below_as_drawn(piece, scene, colours, served) == [], name
            measured += sum(1 for _ in texts(scene))
    assert measured > 0


def test_the_measure_of_a_text_reads_each_combination(drawn: Mapping[str, Any]) -> None:
    """A text below its contrast in one combination alone is found there, so the test above
    reads what the brand gives in each."""
    card = drawn["card"]
    colours = colours_of(card)
    last = sorted(card.keys)[-1]
    weak = {**colours["text-secondary"], last: colours["surface"][last]}
    [(_, scene), *_] = scenes_of(card)
    found = below_as_drawn(card, scene, {**colours, "text-secondary": weak}, card.keys)
    assert found
    assert all(finding.code == "contrast-drawn" for finding in found)
    assert all(f"`{last}`" in finding.message for finding in found)


# --- the starter's components on an order's steps ---------------------------------------------

#: How many levels each slide of the audit draws, so its steps run from the first end to the
#: last through three between.
AUDITED_PLACES = 5

#: Each starter component that paints from its colour family, so that a place of a list may
#: give it a step, with the words for its options it is audited with, and the fields of one
#: level it draws (DEC-032 point 8). Each part that lies on its fill is drawn.
AUDITED: dict[str, tuple[dict[str, str], dict[str, Any]]] = {
    "level": (
        {},
        {"head": "A level", "text": ["Plain, then ", {"text": "strong", "style": "strong"}]},
    ),
    "card": (
        {"fill": "tint", "bar": "left"},
        {
            "head": "A card",
            "tag": "tag",
            "text": ["Plain, then ", {"text": "strong", "style": "strong"}],
        },
    ),
    "tag": ({}, {"label": "A tag"}),
    "group": ({}, {"head": "A group", "tag": "tag", "items": [{"id": "item", "head": "An item"}]}),
    "code": (
        {},
        {
            "head": "A code block",
            "text": [
                {"text": "$ ", "style": "prompt"},
                {"text": "pkit status", "style": "command"},
                {"text": "  # a comment\n", "style": "comment"},
                "plain output",
            ],
        },
    ),
    "aside": ({}, {"head": "An aside", "command": "$ pkit status", "text": "Its text."}),
    "button": ({}, {"label": "A button"}),
    "field": ({}, {"label": "A field", "value": "Its value", "note": "Its note."}),
    "header": (
        {"fill": "tint"},
        {"title": "A header", "links": [{"id": "link", "label": "A link"}]},
    ),
    "section": ({"fill": "tint"}, {"head": "A section", "text": "Its text."}),
}

#: What the audit finds below its contrast on the neutral brand's steps, each as the
#: component drawn as a level, and the part and the paint of what falls below: a part painted
#: with a shared role over the step (the starter's README, *An order's steps*). No part
#: painted in the order's text over a fill outside its family is drawn on a step.
FAILS_ON_STEPS = {
    ("code", "text", "accent"),
    ("code", "text", "text-secondary"),
    ("header", "navigation/links[link]/label", "accent"),
}


def audit_location(root: Path) -> Path:
    """A location that holds the foundations, the starter and the neutral brand being built,
    and for each component of `AUDITED` a figure, named for the component, that draws it as
    each level of a `layers` that gives its levels the steps, in every combination of the
    brand's value axes. A figure is as tall as what it holds."""
    built = {
        name: hold_shipped(root, name).version for name in ("foundations", "starter", "neutral")
    }
    for name, (words, fields) in AUDITED.items():
        levels = [{"id": f"level-{place}", **fields} for place in range(1, AUDITED_PLACES + 1)]
        body = {
            "use": "starter/layers",
            "level": {"use": f"starter/{name}", **words},
            "levels": levels,
        }
        folder = root / "visual" / "pieces" / name
        folder.mkdir(parents=True)
        content = bound("content", body=body)
        (folder / "content.en.yaml").write_text(yaml_text(content), encoding="utf-8")
        piece = bound(
            "piece",
            top="foundations/figure",
            brand="neutral",
            languages=["en"],
            audience="The starter's owner, who audits its components on an order's steps.",
            shown="In the capability's tests.",
            explains=False,
            exports=[],
            state="draft",
            modes={"colour-scheme": ["light", "dark"], "contrast": ["standard", "high"]},
            lock=built,
        )
        (folder / "piece.yaml").write_text(yaml_text(piece), encoding="utf-8")
    return root


def below_on_steps(name: str, piece: Any) -> set[tuple[str, str, str]]:
    """What falls below its contrast in the figure that draws the component `name` as each
    level of a `layers`, as drawn, as `FAILS_ON_STEPS` gives each: the component, the part
    within a level, and the paint of the run that falls below."""
    colours = colours_of(piece)
    found: set[tuple[str, str, str]] = set()
    for served, scene in scenes_of(piece):
        runs = {
            str(text["id"]): {run["fill"] for paragraph in text["paragraphs"] for run in paragraph}
            for text in texts(scene)
        }
        for finding in below_as_drawn(piece, scene, colours, served):
            assert finding.code == "contrast-drawn", finding
            part = finding.where.partition("/body/levels[")[2].partition("]/")[2]
            paints = runs[finding.where]
            found |= {(name, part, paint) for paint in paints if f"`{paint}`" in finding.message}
    return found


def test_the_starters_components_on_an_orders_steps_fall_below_only_where_its_readme_says(
    tmp_path: Path,
) -> None:
    """The starter's owner audits its components on the steps before a release that makes
    them `layers`' default (DEC-032 point 8). Drawn as each level of a `layers` on the
    neutral brand's steps, in every combination of its value axes, only a part painted with
    a shared role over the step falls below its contrast: a code block's prompts, comments
    and commands, and a tinted header's links. Every text and sign each other component lays
    on the step is in the order's text, which keeps its contrast."""
    root = audit_location(project(tmp_path))
    found: set[tuple[str, str, str]] = set()
    for name in AUDITED:
        piece = pl.read_piece(root, "visual", name)
        found |= below_on_steps(name, pl.Project(piece, piece.lock, pl.Held(root, "visual")))
    assert found == FAILS_ON_STEPS


# --- its fonts --------------------------------------------------------------------------------


def named_families(brand: Any) -> set[str]:
    """Each family a font or typography role names, in any combination."""
    families: set[str] = set()
    for role, combination in itertools.product(brand.valued, brand.combinations()):
        value = brand.resolve(role, combination)
        if brand.type_of(role) == "fontFamily":
            families.update(value)
        elif brand.type_of(role) == "typography":
            families.update(value["fontFamily"])
    return families


def weight_of(path: Path) -> int:
    """The weight a font file declares of itself, in its `OS/2` table."""
    font = TTFont(str(path), lazy=True)
    try:
        table: Any = font["OS/2"]
        return int(table.usWeightClass)
    finally:
        font.close()


def test_its_fonts_and_their_licences_are_committed_unchanged() -> None:
    found = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (NEUTRAL / "fonts").iterdir()
    }
    assert found == UNCHANGED


def test_each_font_file_lies_beside_its_licence() -> None:
    for font, licence in LICENCE_OF.items():
        assert (NEUTRAL / "fonts" / font).is_file()
        text = (NEUTRAL / "fonts" / licence).read_text(encoding="utf-8")
        assert "SIL Open Font License, Version 1.1" in text


def test_each_family_it_names_has_its_file(brand: Any) -> None:
    families = named_families(brand)
    files = {brand.font_file(family).name for family in families}
    assert files == set(LICENCE_OF)
    assert families == set(brand.families())


def test_each_typography_roles_weight_is_the_weight_of_its_familys_file(brand: Any) -> None:
    """A family's one file measures and draws it whatever its weight, so a weight its file
    does not have would be drawn in another (DEC-012 point 4, "A weight's own file", and
    DEC-004 point 9). Each weight is so a family of its own."""
    measured = 0
    for role, combination in itertools.product(brand.valued, brand.combinations()):
        if brand.type_of(role) != "typography":
            continue
        value = brand.resolve(role, combination)
        for family in value["fontFamily"]:
            assert weight_of(brand.font_file(family)) == value["fontWeight"], (role, family)
            measured += 1
    assert measured > 0
