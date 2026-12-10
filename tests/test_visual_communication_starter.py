"""The starter, the component library the capability ships to start from (visual-communication
DEC-007): `pkit visual add starter` copies and lists it; every role of its own ends, along
its defaults, at a shared role (DEC-008 point 2); each pattern declares a component field
for each list it repeats (DEC-010, Implications); it holds no raw value; and each
component's reference renders, under the test brand, pass the check and draw each word of
each option and of each field of runs (DEC-007 point 3). The header's, on three axes, is
previewed by `pkit visual render` and checked by `pkit visual check` in each of its twelve
combinations, with nothing failing (DEC-005 point 6). A run that reads a colour family
lies on that family's fill, and one in an order's text on a step of the order
(`components.md`, *Values, states and colour*). A connector's
line reaches 3:1 against what it lies on in every mode, and crosses no item but its ends;
a strong run keeps the body's size and line height. The README names what the components
declare. A network's ties reach, by key path, the items its groups draw (DEC-011 point 3),
and a network at the top starts each of its columns at one height;
no part passes a field of runs on (DEC-012 point 8); a pattern placed inside another draws
within it with no overflow; a panel's span gives its share of the row (DEC-010 point 4);
the panels of a row end on one edge where one holds panels of its own; a code block's
lines stand as written; and a row of cards keeps its heads at one height, whichever bar
each has, each clear of a top bar. A row's rule lies flush with its cells' bottom, clear of
their text, so an edge wider than a pixel draws no near alignment between them. Each
component that paints from its family places one sign part, which its reference renders
draw within it and clear of its words, a
connector's halfway along its line; a run painted from its family draws its concept's
sign; and a legend's entries draw their concepts' families and signs beside the labels
content gives (DEC-036 points 2, 3 and 6). A column of notes of `layers` stands on its side
of the stack, as tall as it; a note's ties leave it toward the stack and cross no other tie
on a page of the reference renders; a tie from a note in a column of two to a level far
below it leaves by the note's foot, as the README keeps; and a connector's weight gives its
line the width of its role.

The reference renders are the pieces under `tests/fixtures/visual-communication/starter/`,
one for each component, drawn in English and in German. Run in this process
(`tests/in_process.py`); it starts no `pkit`."""

from __future__ import annotations

import copy
import itertools
import json
import math
import re
import shutil
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_html import draw as draw_html
from tests.test_visual_communication_html import forced
from tests.test_visual_communication_svg import COLOURS as FIGURE_COLOURS
from tests.test_visual_communication_svg import scene as figure
from tests.visual_communication_project import (
    CAPABILITY,
    FIXTURES,
    FOUNDATIONS,
    TEST_BRAND,
    TEST_NOTATION,
    bound,
    copy_library,
    hold_shipped,
    importable,
    locked_at,
    project,
    taken,
    version_folder,
    write,
    write_list,
    yaml_text,
)

add, render, check, checks, colour_steps, keys, pl, reading, tokens, svg = load(
    "visual-communication",
    "add.py",
    "render.py",
    "check.py",
    "checks",
    "colour_steps",
    "keys",
    "pipeline",
    "reading",
    "tokens",
    "plugins.svg",
)

STARTER = CAPABILITY / "libraries" / "starter"
PIECES = FIXTURES / "starter" / "pieces"
#: The test brand's version that gives the sizes of the axis `device` (DEC-021 point 2), which
#: the web parts' reference pieces lock.
SIZED_BRAND = FIXTURES / "libraries" / "test-brand" / "1.1.0"
README = STARTER / "README.md"
LANGUAGES = ["en", "de"]
UNRELEASED = {"1.0.0": {"released": False}}

#: The keys of a part, and of its kind's mapping, that paint with a colour role.
PAINTS = ("fill", "stroke")
#: The members of a colour family a paint `:colour.<member>` names (DEC-004 point 10).
MEMBERS = ("fill", "line", "text")
ALIAS = re.compile(r"^\{([A-Za-z0-9_.-]+)\}$")
REFERENCE = re.compile(r"@([A-Za-z0-9_.-]*[A-Za-z0-9_-])")
FAMILY_TEXT = re.compile(r"^family\.([a-z]+)\.text$")


def read(path: Path) -> Any:
    return reading.read_yaml(path)


def roles(folder: Path) -> dict[str, Mapping[str, Any]]:
    return dict(read(folder / "roles.yaml")["roles"])


SHARED = roles(FOUNDATIONS)
OWN = roles(STARTER)
DECLARED = {**SHARED, **OWN}
COMPONENTS = {path.stem: read(path) for path in sorted((STARTER / "components").glob("*.yaml"))}


def options(component: Mapping[str, Any]) -> dict[str, list[str]]:
    return {name: list(words) for name, words in (component.get("options") or {}).items()}


def run_words(component: Mapping[str, Any]) -> dict[str, list[str]]:
    """Each field of runs of `component`, with the words of its run styles."""
    fields = (component.get("fields") or {}).get("properties") or {}
    return {
        name: list(schema["x-pkit-runs"])
        for name, schema in fields.items()
        if "x-pkit-runs" in schema
    }


def leaves(value: Any) -> Iterator[Any]:
    """Each value `value` gives, through the branches of each switch (`by`)."""
    if isinstance(value, Mapping) and "by" in value:
        for word, branch in value.items():
            if word != "by":
                yield from leaves(branch)
    else:
        yield value


def scalars(value: Any) -> Iterator[Any]:
    """Every scalar within `value`."""
    if isinstance(value, Mapping):
        for each in value.values():
            yield from scalars(each)
    elif isinstance(value, list):
        for each in value:
            yield from scalars(each)
    else:
        yield value


def paints(part: Mapping[str, Any]) -> Iterator[Any]:
    """Each paint of a part, through every switch."""
    for kind in ("box", "ellipse", "text", "line"):
        drawing = part.get(kind)
        if isinstance(drawing, Mapping):
            for key in PAINTS:
                if key in drawing:
                    yield from leaves(drawing[key])


# --- the copy ---------------------------------------------------------------------------------


def files_of(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def test_add_copies_the_starter_whole_and_lists_it_shipped(tmp_path: Path) -> None:
    """What the capability ships by default, as the tree holds it: the newest released
    version, with its record's entry, or the version being built where none is released."""
    ships = taken("starter")
    root = project(tmp_path)
    added = run_main(add, "starter", cwd=root)
    assert added.returncode == 0, added.stderr
    copy = root / "visual" / "libraries" / "standard/parts" / ships.version
    assert files_of(copy) == files_of(ships.folder)
    listed = read(root / "visual" / "libraries" / "libraries.yaml")
    versions = {ships.version: ships.entry}
    assert listed == bound(
        "libraries", libraries={"starter": {"source": {"kind": "shipped"}, "versions": versions}}
    )


# --- its roles and its patterns ---------------------------------------------------------------


@pytest.mark.parametrize("role", sorted(OWN))
def test_each_own_role_ends_along_its_defaults_at_a_shared_role_of_its_type(role: str) -> None:
    seen = [role]
    while role not in SHARED:
        alias = ALIAS.match(str(OWN[role].get("default", "")))
        assert alias, f"`{role}` has no default that is an alias: {seen}"
        target = alias.group(1)
        assert target in DECLARED, f"`{role}` defaults to `{target}`, which no library declares"
        assert DECLARED[target]["type"] == OWN[seen[0]]["type"], seen
        assert target not in seen, f"a loop of defaults: {[*seen, target]}"
        seen.append(target)
        role = target
    assert all(name.startswith("starter.") for name in seen[:-1])


@pytest.mark.parametrize("name", sorted(COMPONENTS))
def test_each_list_a_component_repeats_has_a_component_field(name: str) -> None:
    component = COMPONENTS[name]
    fields = (component.get("fields") or {}).get("properties") or {}
    lists = component.get("lists") or {}
    for part in component["parts"].values():
        if "repeat" not in part:
            continue
        declared = lists.get(part["repeat"])
        assert declared and "component" in declared, (name, part["repeat"])
        assert fields[declared["component"]]["type"] == "object"
        drawn = COMPONENTS[part["draw"].removeprefix("starter/")]
        assert ("ends" in declared) == bool(drawn.get("ends")), (name, part["repeat"])


@pytest.mark.parametrize("name", sorted(COMPONENTS))
def test_a_component_holds_no_raw_value(name: str) -> None:
    component = COMPONENTS[name]
    for part, value in component["parts"].items():
        for paint in paints(value):
            if paint.startswith(":colour."):
                assert paint.removeprefix(":colour.") in MEMBERS, (name, part, paint)
            else:
                assert DECLARED[paint]["type"] == "color", (name, part, paint)
        style = (value.get("text") or {}).get("style")
        for each in leaves(style) if style is not None else ():
            assert DECLARED[each]["type"] == "typography", (name, part, each)
    for key in ("parts", "values", "preferred"):
        for scalar in scalars(component.get(key) or {}):
            assert not isinstance(scalar, (int, float)) or isinstance(scalar, bool), (name, key)
            for reference in REFERENCE.findall(str(scalar)):
                assert reference in DECLARED, (name, key, reference)


def test_each_default_of_its_own_roles_is_an_alias_never_a_value() -> None:
    assert [
        role for role, declared in OWN.items() if not ALIAS.match(str(declared.get("default")))
    ] == []


# --- the reference renders --------------------------------------------------------------------


@pytest.fixture(scope="module")
def location(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A location that holds the foundations and the starter being built as the capability
    ships them, the released version of their number where it is released, the test brand,
    its version that gives sizes, and the test notation, and the starter's reference
    pieces, each locked at the versions being built."""
    return reference_location(project(tmp_path_factory.mktemp("starter")))


def reference_location(root: Path) -> Path:
    """The location of `location`, laid out in the project at `root`."""
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    copy_library(root, SIZED_BRAND, "test-brand", "1.1.0")
    copy_library(root, TEST_NOTATION, "test-notation", "1.0.0")
    write_list(
        root,
        {
            "test-brand": {
                "source": {"kind": "project"},
                "versions": {**UNRELEASED, "1.1.0": {"released": False}},
            },
            "test-notation": {"source": {"kind": "project"}, "versions": UNRELEASED},
        },
    )
    built = {name: hold_shipped(root, name).version for name in ("foundations", "starter")}
    shutil.copytree(PIECES, root / "visual" / "pieces")
    for folder in (root / "visual" / "pieces").iterdir():
        locked_at(folder, built)
    return root


@pytest.fixture(scope="module")
def projects(location: Path) -> dict[str, Any]:
    """Each reference piece as the engine draws it, by the piece's name."""
    drawn = {}
    for piece_folder in sorted(PIECES.iterdir()):
        piece = pl.read_piece(location, "visual", piece_folder.name)
        drawn[piece_folder.name] = pl.Project(piece, piece.lock, pl.Held(location, "visual"))
    return drawn


@pytest.fixture(scope="module")
def scenes(projects: Mapping[str, Any]) -> dict[tuple[str, str], Mapping[str, Any]]:
    """The scene of each reference piece in each language, by piece and language, at the
    default size: each is drawn at every size with no finding."""
    computed = {}
    for name, drawn in projects.items():
        for language, result in drawn.scenes(facts=drawn.piece.stand_ins):
            assert result.findings == [], (name, language, result.findings)
            if result.scene.size_key == keys.DEFAULT_KEY:
                computed[(name, language)] = result.scene.to_dict()
    return computed


@pytest.fixture(scope="module")
def resolved(projects: Mapping[str, Any]) -> dict[str, tuple[dict[str, Any], list[str]]]:
    """For each reference piece, the test brand's value of each token in each combination
    of modes, by token path, and the combinations the piece is drawn in at the default
    size, those of its scenes in `scenes`."""
    found = {}
    for name, drawn in projects.items():
        values = {path: token["values"] for path, token in drawn.values()["tokens"].items()}
        default = [key for key in drawn.keys if drawn.size_key(key) == keys.DEFAULT_KEY]
        found[name] = (values, default)
    return found


def test_each_component_has_its_reference_piece_pinned_with_the_test_brand() -> None:
    """Each piece locks a version of the starter the capability ships: the components of its
    release 1.0.0 that, and the web parts and the legend the version being built, which adds
    them."""
    shipped = {taken("starter").version, taken("starter", being_built=True).version}
    assert sorted(path.name for path in PIECES.iterdir()) == sorted(COMPONENTS)
    for folder in PIECES.iterdir():
        piece = read(folder / "piece.yaml")
        assert piece["brand"] == "test-brand"
        assert piece["pinned"] is True
        assert piece["languages"] == LANGUAGES
        assert piece["lock"]["starter"] in shipped


def previews(drawn: Any) -> dict[str, str]:
    """Each preview the SVG renderer draws of a piece, by its file's name, with its text."""
    found: dict[str, str] = {}
    results = drawn.scenes(facts=drawn.piece.stand_ins)
    for language, (key,), made in pl.drawn(drawn, results, "svg"):
        found.update(pl.preview_files(drawn.piece.name, language, key, made.pages))
    return found


#: The starter's newest release, which the comparison of the foundations draws each piece
#: with, on both of their versions: the version being built reads roles their release does
#: not declare, such as the gap after a run's sign (DEC-036 point 3).
STARTER_RELEASE = taken("starter")


def on_the_starter_release(name: str) -> bool:
    """Whether the starter's newest release holds the component `name`, whose reference piece
    the comparison of the foundations then draws."""
    return (STARTER_RELEASE.folder / "components" / f"{name}.yaml").is_file()


def on_each_foundations(
    root: Path, released: str = "1.0.0", brand: Mapping[str, str] | None = None
) -> dict[str, dict[str, Any]]:
    """Each piece of the location at `root` whose component the starter's newest release
    holds, drawn with that release on the foundations being built and on their release
    `released`, each of which the location holds: by the foundations' version, each piece's
    document of values and its previews, by the piece's name. Each piece's lock names the
    versions being built. On the foundations' release, the lock names `brand`'s version of
    each library it names instead: a brand's release, which a brand being built on the
    foundations being built follows. What names the version drawn on is left out: the lock
    the document of values holds, and the version a preview's trace gives each component of
    the foundations."""
    built = taken("foundations", being_built=True).version
    starter = STARTER_RELEASE.version
    held = pl.Held(root, "visual")
    drawn: dict[str, dict[str, Any]] = {released: {}, built: {}}
    locks = {
        released: {**(brand or {}), "foundations": released, "starter": starter},
        built: {"foundations": built, "starter": starter},
    }
    for folder in sorted((root / "visual" / "pieces").iterdir()):
        piece = pl.read_piece(root, "visual", folder.name)
        assert piece.lock["foundations"] == built
        if not on_the_starter_release(folder.name):
            continue
        assert not names_a_size(folder), folder.name
        for version, pieces in drawn.items():
            on = pl.Project(piece, {**piece.lock, **locks[version]}, held)
            values = {field: value for field, value in on.values().items() if field != "lock"}
            named = re.escape(version)
            traced = re.compile(rf'(data-component="foundations/[^"]*" data-version="){named}"')
            files = {name: traced.sub(r'\1"', text) for name, text in previews(on).items()}
            pieces[folder.name] = (values, files)
    return drawn


#: The shared roles the foundations being built add to their release 1.0.0, each by the role
#: its default aliases (DEC-004 point 7, DEC-032 point 1, DEC-036 point 3), the type of a
#: page's title and the lead type among them (DEC-008 point 2, DEC-072 point 1).
ADDED_ROLES = {
    "size.site": "size.slide",
    "size.line": "size.figure",
    "space.sign-gap": "space.1",
    "space.ground-room": "space.1",
    "space.ground-corner": "space.1",
    "family.order.first": "family.neutral.fill",
    "family.order.last": "family.neutral.fill",
    "family.order.text": "family.neutral.text",
    "type.title": "type.heading",
    "type.lead": "type.body",
}

#: The tokens the deck of the foundations being built declares, each by the shared role its
#: default aliases (DEC-035 point 4): its title's, the type their release 1.0.0 draws it in,
#: its lead's, the lead type, whose own default is the type that release draws the lead in
#: (DEC-072 point 3), and the step of the margin at a page's top and foot, the largest step
#: of space, two of which that release's margin is (DEC-082 point 1).
DECK_TOKENS = {
    "component.foundations.deck.title": "type.heading",
    "component.foundations.deck.lead": "type.lead",
    "component.foundations.deck.end-margin-step": "space.4",
}

#: Where the deck of the foundations being built places its parts other than their release
#: 1.0.0: each line of its file, with the line the release holds in its place. Its lead
#: stands a small space under its title, not a medium one, and its visual reaches down to
#: one large space above its limit or its foot only where each is drawn, where the
#: release leaves two above its footer on a slide with no limit. Its foot holds a slide's
#: documents under its footer, which a slide that gives none leaves where the release
#: places it (DEC-056 point 4). A page's title, on a slide, and the link at a cover's foot
#: stand by the margin at its top and foot, which the release's single margin gives on every
#: side (DEC-082 point 1).
DECK_PLACES = {
    'y: "=end-margin"': 'y: "=margin"',
    'y: "=:height - end-margin - link.height"': 'y: "=:height - margin - link.height"',
    'y: "=title.bottom + @space.2"': 'y: "=title.bottom + @space.3"',
    'height: "=limit.y - min(limit.height, @space.1) / @space.1 * @space.4 - visual.y"': (
        'height: "=limit.y - @space.4 - visual.y"'
    ),
    'y: "=min(footer.y, number.y) - @space.4 - limit.height"': (
        'y: "=footer.y - @space.4 - limit.height"'
    ),
    (
        'y: "=documents.y - min(footer.height, documents.height, @space.1) / @space.1 * '
        '@space.2 - footer.height"'
    ): 'y: "=:height - margin - footer.height"',
}


#: The slide's number, which the foundations being built add (#3677), and the room the
#: footer and the documents leave it, each with how often the deck writes it: taken back,
#: the slide draws no number, and its foot's texts take the slide's width between its
#: margins, as on their release 1.0.0.
DECK_NUMBER = (
    (
        "      number:\n"
        "        text: {fact: page, style: type.body, fill: text-secondary}\n"
        '        x: "=:width - margin - number.width"\n'
        '        y: "=:height - end-margin - number.height"\n',
        "",
        1,
    ),
    (' - number.width - @space.4"', '"', 2),
)


def with_the_releases_deck_places(root: Path) -> None:
    """The copy of the foundations being built in the location at `root`, its deck placing
    its parts where their release 1.0.0 places them (`DECK_PLACES`), with no slide's number
    (`DECK_NUMBER`): so a comparison with that release finds whatever else the version being
    built changes."""
    built = taken("foundations", being_built=True).version
    path = version_folder(root, "foundations", built) / "components" / "deck.yaml"
    text = path.read_text(encoding="utf-8")
    for line, released in DECK_PLACES.items():
        assert text.count(line) == 1, line
        text = text.replace(line, released)
    for written, released, count in DECK_NUMBER:
        assert text.count(written) == count, written
        text = text.replace(written, released)
    path.write_text(text, encoding="utf-8")


def names_a_size(folder: Path) -> bool:
    """Whether the reference piece in `folder` is drawn at the sizes of the axis `device`, as
    each web part's is: the foundations' release 1.0.0 declares no such axis (DEC-021
    point 2)."""
    return "device" in (read(folder / "piece.yaml").get("modes") or {})


#: The reference pieces that name no size, by name.
UNSIZED = [folder.name for folder in sorted(PIECES.iterdir()) if not names_a_size(folder)]
#: The reference pieces the comparison of the foundations draws, by name: those of the
#: components the starter's newest release holds.
ON_THE_RELEASE = [name for name in sorted(COMPONENTS) if on_the_starter_release(name)]


def as_released(values: Mapping[str, Any], given: Collection[str] = ()) -> dict[str, Any]:
    """A piece's document of values drawn on the foundations being built, as on their release
    1.0.0: without the roles they add and their deck's tokens. Each takes the value of the
    role its default aliases where the brand gives it none, as the test brand 1.0.0 gives
    none (DEC-004 point 7, DEC-035 point 4); `given` names those the brand gives a value of
    its own."""
    added = {**ADDED_ROLES, **DECK_TOKENS}
    for path, aliased in added.items():
        if path not in given:
            assert values["tokens"][path] == values["tokens"][aliased], path
    tokens = {path: token for path, token in values["tokens"].items() if path not in added}
    return {**values, "tokens": tokens}


def test_each_reference_render_draws_on_the_foundations_being_built_as_on_their_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The foundations being built add the size axis `device`, the roles `size.site`,
    `size.line`, those of a run's sign and ground and an order's, the type of a page's title,
    the lead type and their deck's tokens to their release 1.0.0, and the test brand 1.0.0
    gives no size (DEC-021 points 2 and 9, DEC-022 point 3, DEC-035 point 4, DEC-036 point 3,
    DEC-072 point 3). Their deck places its lead and its visual otherwise, stands a page's
    ends by a margin of its own, and numbers its slides, which the comparison takes back
    (`DECK_PLACES`, `DECK_NUMBER`; DEC-082 point 1). So each reference piece of a component the
    starter's release holds, drawn with that release, draws on them as on their release,
    byte for byte: each preview, but for the foundations' version they name, and its
    values, but for the roles and the tokens they add. The starter being built reads roles
    their release does not declare, and its web parts name the sizes, which that release
    does not declare either."""
    importable(monkeypatch, svg)
    root = reference_location(project(tmp_path))
    hold_shipped(root, "foundations", version="1.0.0")
    hold_shipped(root, "starter", being_built=False)
    with_the_releases_deck_places(root)
    drawn = on_each_foundations(root)
    released, built = drawn.values()
    assert sorted(built) == ON_THE_RELEASE
    for name, (values, files) in built.items():
        assert files, name
        assert (as_released(values), files) == released[name], name


#: The labels of the calls for attention on concepts' signs (DEC-036 point 8).
SIGN_LABELS = ("concept-unsigned", "sign-missing", "run-sign-missing", "sign-shared")

#: What the reference pieces ask for attention on their concepts' signs (DEC-036 point 8), in
#: the order the check reports it: the test notation's two concepts that map no sign. Each
#: starter component draws the sign of a concept that has one, so none asks for more. Each is
#: its level, its label, its library, its file within the library's version and where.
UNSIGNED = [
    ("attention", "concept-unsigned", "test-notation", "notation.yaml", "concepts.service"),
    ("attention", "concept-unsigned", "test-notation", "notation.yaml", "concepts.store"),
]


#: The labels of the checks of boxes (DEC-046 point 3, DEC-067). They ask the reviewer for
#: attention on places of the reference pieces, such as a text whose insets at the top and
#: the bottom of its card's box differ by 1.6 px, and fail nothing.
BOX_LABELS = ("near-alignment", "near-alignment-between-groups", "box-overlap")

#: The fact the check of a text's size states on a piece that names no medium, as no
#: reference piece does, which the tests read apart (DEC-055 point 10).
UNMEASURED = "text-size-unmeasured"

#: The labels the tests of the reference pieces' checks read apart from the rest.
APART = ("component-experimental", *SIGN_LABELS, *BOX_LABELS, UNMEASURED)


def unmeasured(judged: Iterable[tuple[Any, str]]) -> list[tuple[str, str, str]]:
    """The statements of the check of a text's size among a check's findings, `judged`,
    each with its level, file and place."""
    return [
        (level, finding.file, finding.where)
        for finding, level in judged
        if finding.code == UNMEASURED
    ]


def no_medium(pieces: Iterable[str]) -> list[tuple[str, str, str]]:
    """The statement on each of `pieces`, which names no medium: a fact at its `media`, once
    for every language and key (DEC-055 point 10)."""
    return [("fact", f"visual/pieces/{piece}/piece.yaml", "media") for piece in sorted(pieces)]


def box_levels(judged: Iterable[tuple[Any, str]]) -> set[str]:
    """The levels of the calls of the checks of boxes among a check's findings, `judged`."""
    return {level for finding, level in judged if finding.code in BOX_LABELS}


def on_signs(judged: Iterable[tuple[Any, str]]) -> list[tuple[str, str, str, str, str]]:
    """The calls for attention on concepts' signs among a check's findings, `judged`, as
    `UNSIGNED` gives each."""
    found = []
    for finding, level in judged:
        if finding.code in SIGN_LABELS:
            name, _, version = finding.library.partition("@")
            within = finding.file.partition(f"/{version}/")[2]
            found.append((level, finding.code, name, within, finding.where))
    return found


def test_every_reference_piece_passes_the_check_under_the_test_brand(location: Path) -> None:
    """The test brand's newest version, the one the check of a version alone reads (DEC-019),
    states, once, that it gives `picture.logo` no value, and no piece states it (DEC-025
    point 9): a header draws with no logo. Beside it, the pieces ask for attention on the
    concepts that map no sign, and on the places the checks of boxes name."""
    report = checks.check(location)
    found = [
        (level, finding.code, finding.file, finding.where)
        for finding, level in report.judged
        if finding.code not in APART
    ]
    assert found == [
        (
            "fact",
            "picture-role-unvalued",
            "visual/libraries/test-brand/brand/1.1.0/",
            "picture.logo",
        )
    ]
    assert on_signs(report.judged) == UNSIGNED
    assert unmeasured(report.judged) == no_medium(COMPONENTS)
    assert box_levels(report.judged) <= {"attention"}
    assert not report.failed()
    assert report.summary == [
        f"{len(COMPONENTS)} piece(s) in `visual`: the scenes of 0 read from their findings "
        f"record, of {len(COMPONENTS)} computed now, of 0 not checked."
    ]


#: The reference piece drawn on three axes, one of them a size axis: the header's, on
#: `colour-scheme`, `contrast` and `device`.
THREE_AXES = "header"

#: The width the test brand's version that gives sizes gives a site's page, its `size.site`,
#: at each mode of `device`.
SITE_WIDTHS = {"desktop": 1440.0, "tablet": 768.0, "phone": 320.0}

#: An attribute of a preview's root element.
ATTRIBUTE = re.compile(r'([a-z-]+)="([^"]*)"')


def named_combinations(name: str) -> dict[str, dict[str, str]]:
    """Each combination of the modes the reference piece `name` names, one mode on each
    axis, by its key as DEC-004 point 3 spells it: each axis whose mode is not the
    foundations' default for it, as `<axis>.<mode>`, in the order of the axes' names and
    joined by `+`, or `default` where every mode is its axis's default."""
    modes = read(PIECES / name / "piece.yaml")["modes"]
    defaults = {
        axis: each["default"] for axis, each in read(FOUNDATIONS / "roles.yaml")["axes"].items()
    }
    axes = sorted(modes)
    found = {}
    for chosen in itertools.product(*(modes[axis] for axis in axes)):
        combination = dict(zip(axes, chosen, strict=True))
        spelled = [f"{axis}.{mode}" for axis, mode in combination.items() if mode != defaults[axis]]
        found["+".join(spelled) or "default"] = combination
    return found


def root_attributes(text: str) -> dict[str, str]:
    """The attributes of the root element of a preview, by name."""
    found = re.match(r"<svg ([^>]*)>", text)
    assert found is not None
    return dict(ATTRIBUTE.findall(found.group(1)))


def test_a_piece_on_three_axes_has_a_preview_for_each_language_in_each_combination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`pkit visual render` draws the header in each of the twelve combinations it names, in
    each language: a preview of each page, which names its language and its key, at its
    device's width (DEC-005 point 6, DEC-021 point 1). No two previews of one page in one
    language are alike but for the key they name, so each draws its own combination."""
    importable(monkeypatch, svg)
    root = reference_location(project(tmp_path))
    shown = run_main(render, THREE_AXES, cwd=root)
    assert shown.returncode == 0, shown.stderr
    combinations = named_combinations(THREE_AXES)
    assert len(combinations) == 12
    # Each preview's file name, with its language, its key, its page and its width.
    expected: dict[str, tuple[str, str, int, float]] = {}
    for language in LANGUAGES:
        pages = read(PIECES / THREE_AXES / f"content.{language}.yaml")["pages"]
        for key, combination in combinations.items():
            for page in range(1, len(pages) + 1):
                width = SITE_WIDTHS[combination["device"]]
                expected[f"{THREE_AXES}.{language}.{key}.{page}.svg"] = (language, key, page, width)
    folder = root / render.PREVIEWS / THREE_AXES
    drawn = {path.name: path.read_text(encoding="utf-8") for path in folder.glob("*.svg")}
    assert sorted(drawn) == sorted(expected)
    said = f"previews: {len(expected)} file(s) in {render.PREVIEWS}/{THREE_AXES}/"
    assert said in shown.stdout.splitlines()
    unkeyed: dict[tuple[str, int], set[str]] = {}
    for name, (language, key, page, width) in expected.items():
        attributes = root_attributes(drawn[name])
        named = (attributes["data-language"], attributes["data-key"], float(attributes["width"]))
        assert named == (language, key, width), name
        text = drawn[name].replace(f' data-key="{key}"', "", 1)
        unkeyed.setdefault((language, page), set()).add(text)
    assert {at: len(texts) for at, texts in unkeyed.items()} == {
        at: len(combinations) for at in unkeyed
    }


def test_a_piece_on_three_axes_is_checked_in_each_combination_and_nothing_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`pkit visual check` computes the header's scene at each size in each language, and
    measures its texts' contrast in each combination that scene serves (DEC-005 point 13,
    DEC-004 point 8): each of the twelve, once in each language. Nothing it finds fails, and
    once the render keeps the findings record, the check reads the same findings from it."""
    importable(monkeypatch, svg)
    root = reference_location(project(tmp_path))
    measured: list[tuple[str, str]] = []
    measure = checks.drawn_contrast

    def measuring(
        scene: Mapping[str, Any], colours: Mapping[str, Any], served: Sequence[str]
    ) -> Any:
        measured.extend((scene["language"], key) for key in served)
        return measure(scene, colours, served)

    monkeypatch.setattr(checks, "drawn_contrast", measuring)
    unbounded = {"PKIT_COMMAND_DEADLINE": None}
    computed = run_main(check, THREE_AXES, cwd=root, env=unbounded)
    assert computed.returncode == 0, computed.stdout
    summary, *found = computed.stdout.splitlines()
    assert summary == (
        f"the piece `{THREE_AXES}` in `visual`: the scenes of 0 read from their findings "
        f"record, of 1 computed now, of 0 not checked."
    )
    assert found and not [line for line in found if line.startswith("  error ")]
    assert sorted(measured) == sorted(itertools.product(LANGUAGES, named_combinations(THREE_AXES)))
    assert run_main(render, THREE_AXES, cwd=root).returncode == 0
    recorded = run_main(check, THREE_AXES, cwd=root, env=unbounded)
    assert recorded.returncode == 0, recorded.stdout
    assert recorded.stdout.splitlines() == [
        f"the piece `{THREE_AXES}` in `visual`: the scenes of 1 read from their findings "
        f"record, of 0 computed now, of 0 not checked.",
        *found,
    ]


def elements(element: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    yield element
    for child in element.get("children", []):
        yield from elements(child)


#: A step of a source's field path: a key, then the item of each list it leads into, by
#: `[<id>]` or by `#<place>` from 1 (`components.md`, *Sources*).
SOURCE_STEP = re.compile(r"^([A-Za-z0-9_-]+)((?:\[[^\]]+\]|#\d+)*)$")
SOURCE_ITEM = re.compile(r"\[([^\]]+)\]|#(\d+)")


def at_source(content: Any, path: str) -> Any:
    """What a content file holds at the field path a scene's source names."""
    value = content
    for step in path.split("."):
        found = SOURCE_STEP.match(step)
        assert found, (path, step)
        value = value[found.group(1)]
        for item, place in SOURCE_ITEM.findall(found.group(2)):
            if item:
                [value] = [
                    each for each in value if isinstance(each, Mapping) and each.get("id") == item
                ]
            else:
                value = value[int(place) - 1]
    return value


def run_word(run: Mapping[str, Any], words: list[str], content: Any) -> str:
    """The word of a drawn run: the style the content names on it, read at its style's
    source, else its field's first word."""
    source = str(run["sources"]["style"])
    if not source.startswith("content:"):
        return words[0]
    return str(at_source(content, source.removeprefix("content:")))


def drawn_words(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> dict[tuple[str, str], set[str]]:
    """The words each option, and each field of runs, of each starter component took in
    the scenes of `language`. A run's word is read from its content, where its style's
    source names it, since two words may take one role and one paint."""
    words: dict[tuple[str, str], set[str]] = {}
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        content = read(PIECES / piece / f"content.{lang}.yaml")
        for element in elements(scene):
            component = str(element.get("component", ""))
            if not component.startswith("starter/"):
                continue
            name = component.removeprefix("starter/")
            for option, word in (element.get("options") or {}).items():
                words.setdefault((name, option), set()).add(word)
            for field, declared in run_words(COMPONENTS[name]).items():
                for child in element.get("children", []):
                    if child["id"] != f"{element['id']}/{field}":
                        continue
                    for paragraph in child["paragraphs"]:
                        for run in paragraph:
                            word = run_word(run, declared, content)
                            words.setdefault((name, field), set()).add(word)
    return words


def styled_runs(component: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    """For each field of runs of a component whose every word takes a role of its own,
    such as the card, the run word each typography role its text part's style switch
    gives stands for."""
    found = {}
    for field, words in run_words(component).items():
        [part] = [
            part
            for part in component["parts"].values()
            if (part.get("text") or {}).get("content") == field
        ]
        style = part["text"]["style"]
        assert style["by"] == field
        by_style = {style[word]: word for word in words}
        assert len(by_style) == len(words)
        found[field] = by_style
    return found


@pytest.mark.parametrize("language", LANGUAGES)
def test_each_word_of_each_option_and_of_each_field_of_runs_is_drawn(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    words = drawn_words(scenes, language)
    for name, component in COMPONENTS.items():
        for option, declared in {**options(component), **run_words(component)}.items():
            assert words.get((name, option), set()) == set(declared), (name, option)


def frames(
    element: Mapping[str, Any], x: float = 0.0, y: float = 0.0
) -> Iterator[tuple[Mapping[str, Any], tuple[float, float, float, float]]]:
    """Each element below `element`, in the order drawn, with its frame on its page."""
    left, top = x + element["x"], y + element["y"]
    yield element, (left, top, left + element["width"], top + element["height"])
    for child in element.get("children", []):
        yield from frames(child, left, top)


#: The text on every step of an order, which the foundations declare (DEC-032 point 1).
ORDER_TEXT = read(FOUNDATIONS / "roles.yaml")["order"]["text"]


def holds_its_text(fill: str, text: str) -> bool:
    """Whether a box of `fill` is the ground a run in the paint `text` lies on: its family's
    fill, or, for the order's text, a step of the order (DEC-032 point 4)."""
    if text == ORDER_TEXT:
        return colour_steps.is_step(fill)
    family = FAMILY_TEXT.match(text)
    return family is not None and fill == f"family.{family.group(1)}.fill"


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_text_in_a_familys_text_lies_on_that_familys_fill(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """And a text in the order's text on a step: the levels of layers take one each."""
    checked = on_steps = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        pages = [each for each in elements(scene) if each.get("page")]
        for page in pages:
            boxes: list[tuple[str, tuple[float, float, float, float]]] = []
            for element, frame in frames(page):
                if element["type"] == "box":
                    boxes.append((element.get("fill", ""), frame))
                for paragraph in element.get("paragraphs", []):
                    for run in paragraph:
                        if FAMILY_TEXT.match(run["fill"]) is None:
                            continue
                        checked += 1
                        on_steps += run["fill"] == ORDER_TEXT
                        assert any(
                            holds_its_text(fill, run["fill"])
                            and under[0] <= frame[0]
                            and under[1] <= frame[1]
                            and frame[2] <= under[2]
                            and frame[3] <= under[3]
                            for fill, under in boxes
                        ), (piece, element["id"], run["text"])
    assert checked > on_steps > 0


#: Every combination of the modes of the foundations' value axes, which every brand has
#: whole: a piece drawn in each of their modes is drawn in all of them. The test brand gives
#: no size (DEC-021 point 2).
COMBINATIONS = math.prod(
    len(axis["modes"])
    for axis in read(FOUNDATIONS / "roles.yaml")["axes"].values()
    if axis["kind"] == "value"
)
#: How many points of each stretch of a connector's route are measured.
SAMPLES = 16

Point = tuple[float, float]
#: A box drawn on a page: its fill, its frame on the page, and its trace id.
Painted = tuple[str, tuple[float, float, float, float], str]


def connector_lines(
    page: Mapping[str, Any],
) -> Iterator[tuple[Mapping[str, Any], list[Point], list[Painted]]]:
    """Each line a starter connector draws on `page`, with the points of its route on the
    page, and the boxes drawn before it."""
    connectors: set[str] = set()
    boxes: list[Painted] = []
    for element, frame in frames(page):
        if element.get("component") == "starter/connector":
            connectors.add(str(element["id"]))
        if element["type"] == "box" and element.get("fill"):
            boxes.append((str(element["fill"]), frame, str(element["id"])))
        if element["type"] == "line" and str(element["id"]).rpartition("/")[0] in connectors:
            left, top = frame[0] - element["x"], frame[1] - element["y"]
            ends = element.get("points") or [
                {"x": element["x1"], "y": element["y1"]},
                {"x": element["x2"], "y": element["y2"]},
            ]
            route = [(left + point["x"], top + point["y"]) for point in ends]
            yield element, route, list(boxes)


def inside(route: list[Point]) -> Iterator[Point]:
    """Points along each stretch of a route, short of its two ends, where it meets its items."""
    for (x1, y1), (x2, y2) in itertools.pairwise(route):
        for step in range(SAMPLES):
            share = (step + 0.5) / SAMPLES
            yield x1 + (x2 - x1) * share, y1 + (y2 - y1) * share


def holding(point: Point, boxes: list[Painted]) -> list[Painted]:
    """The boxes that hold `point`, the last drawn first."""
    x, y = point
    return [
        box
        for box in reversed(boxes)
        if box[1][0] <= x <= box[1][2] and box[1][1] <= y <= box[1][3]
    ]


def under(point: Point, boxes: list[Painted]) -> list[str]:
    """The fills of the boxes that hold `point`, the last drawn first."""
    return [fill for fill, _, _ in holding(point, boxes)]


def holds(owner: str, end: str) -> bool:
    """Whether the element whose trace id is `owner` is the element `end`, or holds it:
    a trace id is the path of instances, parts and items that lead to an element."""
    return end == owner or end.startswith(f"{owner}/")


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_connectors_line_reaches_3_to_1_against_what_it_lies_on_in_every_mode(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]],
    resolved: Mapping[str, tuple[Mapping[str, Any], list[str]]],
    language: str,
) -> None:
    """A connector's line is a mark nothing beside it shows, so it needs WCAG's contrast
    for marks against the fill under it (WCAG 2.1, 1.4.11), in each mode of the test
    brand, at every point of its route."""
    measured = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        values, keys = resolved[piece]
        assert len(keys) == COMBINATIONS, (piece, keys)
        for page in [each for each in elements(scene) if each.get("page")]:
            for line, route, boxes in connector_lines(page):
                assert str(line["stroke"]).startswith("family."), (piece, line["id"])
                grounds = {under(point, boxes)[0] for point in inside(route)}
                for ground in grounds:
                    for key in keys:
                        ratio = tokens.contrast_ratio(
                            values[line["stroke"]][key], values[ground][key]
                        )
                        assert ratio >= tokens.LEVELS["marks"], (
                            piece,
                            line["id"],
                            ground,
                            key,
                            round(ratio, 2),
                        )
                        measured += 1
    assert measured > 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_connector_crosses_no_item_but_its_ends(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """The connector routes around nothing, so each reference render places its items
    where a tie's line, short of its ends, lies only on the page's background and on the
    boxes of what holds an end, such as the group whose item a tie reaches."""
    checked = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        for page in [each for each in elements(scene) if each.get("page")]:
            for line, route, boxes in connector_lines(page):
                ends = [str(line["attached"][end]["id"]) for end in ("start", "end")]
                for point in inside(route):
                    crossed = [
                        box_id
                        for _, _, box_id in holding(point, boxes)
                        if not any(holds(box_id.rpartition("/")[0], end) for end in ends)
                    ]
                    assert crossed == [], (piece, line["id"], point)
                    assert under(point, boxes)[-1] == "background", (piece, line["id"], point)
                checked += 1
    assert checked > 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_strong_run_keeps_the_size_and_line_height_of_a_plain_run(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]],
    resolved: Mapping[str, tuple[Mapping[str, Any], list[str]]],
    language: str,
) -> None:
    """A strong run of a card's text stands out by its weight alone, so it never breaks
    the line it lies in: its size and its line height are a plain run's, in each mode."""
    roles = {word: role for role, word in styled_runs(COMPONENTS["card"])["text"].items()}
    checked = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        values, keys = resolved[piece]
        for key in keys:
            plain, strong = values[roles["plain"]][key], values[roles["strong"]][key]
            assert strong["fontSize"] == plain["fontSize"], (piece, key)
            assert strong["lineHeight"] == plain["lineHeight"], (piece, key)
            assert strong["fontWeight"] > plain["fontWeight"], (piece, key)
        plain_size = float(values[roles["plain"]]["default"]["fontSize"]["value"])
        plain_height = plain_size * float(values[roles["plain"]]["default"]["lineHeight"])
        for element in elements(scene):
            runs = [run for paragraph in element.get("paragraphs", []) for run in paragraph]
            if not any(run["style"] == roles["strong"] for run in runs):
                continue
            for run in runs:
                assert run["font-size"] == plain_size, (piece, element["id"], run["text"])
            assert element["line-height"] == pytest.approx(plain_height), (piece, element["id"])
            checked += 1
    assert checked > 0


# --- the README --------------------------------------------------------------------------------


def test_the_readme_names_what_the_components_declare() -> None:
    text = README.read_text(encoding="utf-8")
    named = set(re.findall(r"`([^`\s]+)`", text))
    for name, component in COMPONENTS.items():
        expected = {name}
        for option, words in {**options(component), **run_words(component)}.items():
            expected |= {option, *words}
        for listed, declared in (component.get("lists") or {}).items():
            expected |= {listed, declared["component"], *declared.get("ends", [])}
            for field, arrangement in (declared.get("arrangement") or {}).items():
                expected |= {field, *arrangement["words"]}
        assert expected <= named, (name, sorted(expected - named))
    assert set(OWN) <= named, sorted(set(OWN) - named)


# --- patterns that compose, and the code block -------------------------------------------------

#: The starter's patterns, as the README heads each, by its name and the question it answers.
PATTERNS = set(re.findall(r"^### `([a-z-]+)`: ", README.read_text(encoding="utf-8"), re.MULTILINE))
#: The weight on a panel, its words and the share each gives.
SPAN = COMPONENTS["panels"]["lists"]["panels"]["arrangement"]["span"]
#: How far a drawn length may stray from what it should be, for rounding.
EPSILON = 1e-6
#: How far a place on the page, summed from frames each rounded to 1/100 px, may stray.
ROUNDING = 0.02


def by_id(scene: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    """Each element of a scene that carries a trace id, by its trace id."""
    return {str(element["id"]): element for element in elements(scene) if "id" in element}


def ancestors(trace_id: str) -> list[str]:
    """The trace ids of what holds the element `trace_id`, the outermost first."""
    steps = trace_id.split("/")
    return ["/".join(steps[:count]) for count in range(1, len(steps))]


def content_at(content: Any, trace_id: str) -> Any:
    """What a content file holds for the element `trace_id`, where each step of the trace id
    after the top's is a field of the content, or an item of a list by its id."""
    return at_source(content, ".".join(trace_id.split("/")[1:]))


def is_pattern(element: Mapping[str, Any]) -> bool:
    component = str(element.get("component", ""))
    return component.startswith("starter/") and component.removeprefix("starter/") in PATTERNS


def within(inner: tuple[float, ...], outer: tuple[float, ...]) -> bool:
    return (
        outer[0] - EPSILON <= inner[0]
        and outer[1] - EPSILON <= inner[1]
        and inner[2] <= outer[2] + EPSILON
        and inner[3] <= outer[3] + EPSILON
    )


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_networks_ties_reach_the_items_its_groups_draw_by_their_key_paths(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """Each tie of a network ends at the item its end fields' key paths name (DEC-011
    point 3), among them items that a group draws inside a pattern in one of its columns."""
    in_groups = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        content = read(PIECES / piece / f"content.{lang}.yaml")
        drawn = by_id(scene)
        for network, element in drawn.items():
            if element.get("component") != "starter/network":
                continue
            for tie in content_at(content, network).get("ties", []):
                [line] = [
                    each
                    for each in elements(drawn[f"{network}/ties[{tie['id']}]"])
                    if each.get("attached")
                ]
                for field, end in (("from", "start"), ("to", "end")):
                    reached = str(line["attached"][end]["id"])
                    named = f"{network}/{tie[field]['item'].replace('.', '/')}"
                    assert reached == named, (piece, tie["id"], field)
                    owners = [drawn[owner].get("component") for owner in ancestors(reached)]
                    in_groups += "starter/group" in owners
    assert in_groups > 0


def first_items_of_columns(scene: Mapping[str, Any]) -> Iterator[tuple[str, list[float]]]:
    """For each network `scene` draws, its option `align` and the top of the first item of
    each of its columns on the page, left first."""
    for page in [each for each in elements(scene) if each.get("page")]:
        placed = list(frames(page))
        for network, _ in placed:
            if network.get("component") != "starter/network":
                continue
            items = {
                column: [
                    frame[1]
                    for element, frame in placed
                    if ancestors(str(element["id"]))[-1] == network["id"]
                    and str(element["id"]).startswith(f"{network['id']}/{column}[")
                ]
                for column in ("left", "middle", "right")
            }
            tops = [min(found) for found in items.values() if found]
            yield str(network["options"]["align"]), tops


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_network_at_the_top_starts_each_column_at_one_height(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """With `align: top` the first items of a network's columns share their top edge, so a
    flow's first item stands where a reader starts; centred, columns of other heights start
    at other heights, as the starter lays them."""
    found = dict.fromkeys(COMPONENTS["network"]["options"]["align"], False)
    for align, tops in first_items_of_columns(scenes[("network", language)]):
        if align == "top":
            assert max(tops) - min(tops) <= EPSILON, tops
        found[align] = found[align] or max(tops) - min(tops) > EPSILON
    assert found == {"centre": True, "top": False}


@pytest.mark.parametrize("name", sorted(COMPONENTS))
def test_no_part_passes_a_field_of_runs_on_to_a_component_it_places(name: str) -> None:
    """A field of runs is drawn by a text part of the component that declares it (DEC-012
    point 8), as the code block shows a terminal's line with a text part of its own."""
    component = COMPONENTS[name]
    runs = set(run_words(component))
    for part, value in component["parts"].items():
        passed = set((value.get("fields") or {}).values()) & runs
        assert passed == set(), (name, part, sorted(passed))
    for field in runs:
        assert [
            part
            for part in component["parts"].values()
            if (part.get("text") or {}).get("content") == field
        ], (name, field)


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_pattern_placed_inside_another_draws_within_it_with_no_overflow(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """A network holds a pattern of groups, and panels hold a network and panels of their
    own. Each is drawn with no finding (the `scenes` fixture), each of its elements within
    its frame, and each of its texts' lines within the text's own."""
    nested = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        for page in [each for each in elements(scene) if each.get("page")]:
            placed = {str(element["id"]): (element, frame) for element, frame in frames(page)}
            for trace_id, (element, frame) in placed.items():
                outer = [
                    owner
                    for owner in ancestors(trace_id)
                    if owner in placed and is_pattern(placed[owner][0])
                ]
                if not is_pattern(element) or not outer:
                    continue
                nested += 1
                assert within(frame, placed[outer[-1]][1]), (piece, trace_id)
                left, top = frame[0] - element["x"], frame[1] - element["y"]
                for inner, inner_frame in frames(element, left, top):
                    assert within(inner_frame, frame), (piece, inner["id"])
                    for line in inner.get("lines", []):
                        assert line["width"] <= inner["width"] + EPSILON, (piece, inner["id"])
                    measured = inner.get("measured-height", 0.0)
                    assert measured <= inner["height"] + EPSILON, (piece, inner["id"])
    assert nested > 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_panels_span_gives_it_its_share_of_the_row(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """Each panel's width is in proportion to the share its span's word gives it (DEC-010
    point 4), so a wide panel is half as wide again as a normal one. Each word is drawn."""
    spans: set[str] = set()
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        content = read(PIECES / piece / f"content.{lang}.yaml")
        drawn = by_id(scene)
        for trace_id, element in drawn.items():
            if element.get("component") != "starter/panels":
                continue
            widths = []
            for panel in content_at(content, trace_id)["panels"]:
                word = panel.get("span", SPAN["words"][0])
                spans.add(word)
                width = drawn[f"{trace_id}/panels[{panel['id']}]"]["width"]
                widths.append(width / SPAN["shares"][word])
            assert max(widths) == pytest.approx(min(widths)), (piece, trace_id, widths)
    assert spans == set(SPAN["words"])


#: The switch of the families `groups` gives its groups' places, by its option `hue`.
GROUP_HUES = COMPONENTS["groups"]["parts"]["groups"]["colour"]
#: The colour family each concept of the test notation maps to, by `<notation>/<concept>`.
CONCEPT_FAMILIES = {
    f"test-notation/{name}": concept["colour"]
    for name, concept in read(TEST_NOTATION / "notation.yaml")["concepts"].items()
}


def group_family(group: Mapping[str, Any], listed: Mapping[str, Any], place: int, hue: str) -> str:
    """The family a group of `groups` takes (DEC-010 point 6): its concept's, else the one the
    component field `group` names, else its place's under the word `hue`, else the block
    `group`'s own."""
    concept = group.get("concept") or (listed.get("group") or {}).get("concept")
    if concept is not None:
        return CONCEPT_FAMILIES[concept]
    named = GROUP_HUES[hue] or []
    return named[place - 1] if place <= len(named) else COMPONENTS["group"]["colour"]


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_groups_box_takes_its_concepts_family_else_its_places_under_its_hue(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """With `hue: places` the first four groups take a family each, by place, but the one that
    names a concept, and the fifth takes the group block's own. With `plain`, or no word, every
    group takes its concept's family or the block's own, as before the option. Each word is
    drawn, and a group past those the pattern names among them."""
    hues: set[str] = set()
    past = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        content = read(PIECES / piece / f"content.{lang}.yaml")
        drawn = by_id(scene)
        for trace_id, element in drawn.items():
            if element.get("component") != "starter/groups":
                continue
            listed = content_at(content, trace_id)
            hue = listed.get("hue", COMPONENTS["groups"]["options"]["hue"][0])
            hues.add(hue)
            for place, group in enumerate(listed["groups"], start=1):
                family = group_family(group, listed, place, hue)
                past += hue == "places" and place > len(GROUP_HUES["places"])
                box = drawn[f"{trace_id}/groups[{group['id']}]/box"]
                assert box["fill"] == f"family.{family}.fill", (piece, trace_id, group["id"])
    assert hues == set(COMPONENTS["groups"]["options"]["hue"])
    assert past > 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_panels_of_a_row_end_on_one_edge_when_one_holds_panels_of_its_own(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """Each panel is as tall as the tallest, and one that holds panels of its own passes
    that height down to the part it draws last (`components.md`, *What an element asks
    for, and what it gets*). So in a row where a panel holds panels, the lowest box each
    panel draws ends at the row's height. In one such row, the panels within ask for less
    than the row, and their last part takes the rest, its height the engine's."""
    stretched = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        for page in [each for each in elements(scene) if each.get("page")]:
            for element, frame in frames(page):
                if element.get("component") != "starter/panels":
                    continue
                [row] = [each for each in element["children"] if each["id"].endswith("/panels")]
                holding = [
                    each for each in row["children"] if each.get("component") == "starter/panels"
                ]
                if not holding:
                    continue
                left, top = frame[0] + row["x"], frame[1] + row["y"]
                for panel in row["children"]:
                    bottoms = [
                        box[3] for each, box in frames(panel, left, top) if each["type"] == "box"
                    ]
                    edge = top + row["height"]
                    assert max(bottoms) == pytest.approx(edge, abs=ROUNDING), (piece, panel["id"])
                for panel in holding:
                    last = panel["children"][-1]
                    stretched += "component" in last and last["sources"]["height"] == "engine"
    assert stretched > 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_code_blocks_lines_stand_as_written(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """A code block's text takes no width, so no line of it breaks: each paragraph is one
    line, and the block is wider than its widest."""
    checked = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        for element in elements(scene):
            if element.get("component") != "starter/code":
                continue
            [text] = [each for each in element["children"] if each["id"] == f"{element['id']}/text"]
            paragraphs = [line["paragraph"] for line in text["lines"]]
            assert paragraphs == list(range(len(text["paragraphs"]))), (piece, text["id"])
            widest = max(line["width"] for line in text["lines"])
            assert text["x"] + widest < element["width"], (piece, text["id"])
            checked += 1
    assert checked > 0


#: The bar a brand gives the starter in the test below, thicker than the starter's inset.
THICK_BAR = 24.0
#: The parts of a card that hold what its content gives.
HELD_BY_A_CARD = ("head", "tag", "text")


def giving_the_starter(root: Path, version: str, role: str, value: float) -> None:
    """Make the test brand's `version`, in the project at `root`, name the starter and give
    its dimension `starter.<role>` the value `value`, in px (DEC-008 point 4)."""
    brand = version_folder(root, "test-brand", version)
    library = brand / "library.yaml"
    library.write_text(
        library.read_text(encoding="utf-8").replace(
            "  - {name: foundations, major: 1}\n",
            "  - {name: foundations, major: 1}\n  - {name: starter, major: 1}\n",
        ),
        encoding="utf-8",
    )
    base = brand / "tokens" / "base.tokens.json"
    given = json.loads(base.read_text(encoding="utf-8"))
    given["starter"] = {"$type": "dimension", role: {"$value": {"value": value, "unit": "px"}}}
    base.write_text(json.dumps(given), encoding="utf-8")


@pytest.fixture(scope="module")
def thick_bars(location: Path, tmp_path_factory: pytest.TempPathFactory) -> list[Mapping[str, Any]]:
    """The card's reference piece, in each language, under a copy of the test brand that
    names the starter and gives its bar a value of its own (DEC-008 point 4)."""
    root = tmp_path_factory.mktemp("thick-bars") / "project"
    shutil.copytree(location, root)
    giving_the_starter(root, "1.0.0", "bar", THICK_BAR)
    piece = pl.read_piece(root, "visual", "card")
    drawn = pl.Project(piece, piece.lock, pl.Held(root, "visual"))
    computed = []
    for _, result in drawn.scenes(facts=drawn.piece.stand_ins):
        assert result.findings == []
        computed.append(result.scene.to_dict())
    return computed


def space_2(drawn: Any) -> float:
    """The gap the shared role `space.2` gives, in px, under what `drawn` draws with."""
    return float(drawn.env.role("space.2")["value"])


def bar_thickness(drawn: Any) -> float:
    """How thick the starter's role `starter.bar` makes a bar, in px, under what `drawn`
    draws with."""
    return float(drawn.env.role("starter.bar")["value"])


#: A frame on its page: its left, its top, its right and its bottom.
Frame = tuple[float, float, float, float]


def rows_of_cards(scene: Mapping[str, Any]) -> Iterator[list[tuple[str, Frame, dict[str, Frame]]]]:
    """Each row of cards a scene draws: for each card, its bar's word, its frame on its page,
    and the frame on its page of each of its parts, by the part's name."""
    for page in [each for each in elements(scene) if each.get("page")]:
        placed = list(frames(page))
        rows: dict[str, list[tuple[str, Frame, dict[str, Frame]]]] = {}
        for card, card_frame in placed:
            if card.get("component") != "starter/card":
                continue
            prefix = f"{card['id']}/"
            parts = {
                str(element["id"]).removeprefix(prefix): frame
                for element, frame in placed
                if str(element["id"]).startswith(prefix)
            }
            row = rows.setdefault(ancestors(str(card["id"]))[-1], [])
            row.append((card["options"]["bar"], card_frame, parts))
        yield from rows.values()


def assert_heads_stand_at_one_height(scene: Mapping[str, Any]) -> None:
    """That the heads of each row of `scene`'s cards share one height, and that one row
    draws every word of the card's bar."""
    words = []
    for row in rows_of_cards(scene):
        heads = [(bar, parts["head"][1]) for bar, _, parts in row if "head" in parts]
        assert len({top for _, top in heads}) <= 1, heads
        words.append({bar for bar, _ in heads})
    assert set(COMPONENTS["card"]["options"]["bar"]) in words


def gaps_below_top_bars(scene: Mapping[str, Any], thickness: float) -> Iterator[float]:
    """For each card of `scene` with a top bar `thickness` thick, how far below the bar what
    it holds starts. It reads the bar's thickness, not its part's frame, which a bar drawn on
    the card's edge need not keep to the bar."""
    for row in rows_of_cards(scene):
        for bar, card, parts in row:
            if bar == "top":
                held = [frame[1] for name, frame in parts.items() if name in HELD_BY_A_CARD]
                yield min(held) - (card[1] + thickness)


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_row_of_cards_keeps_its_heads_at_one_height_whichever_bar_each_has(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    assert_heads_stand_at_one_height(scenes[("card", language)])


@pytest.mark.parametrize("language", LANGUAGES)
def test_what_a_card_holds_clears_its_top_bar(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]],
    projects: Mapping[str, Any],
    language: str,
) -> None:
    """A card with no head starts its tag or its text there, as the list's cards do."""
    gaps = [
        gap
        for (_, lang), scene in scenes.items()
        if lang == language
        for gap in gaps_below_top_bars(scene, bar_thickness(projects["card"]))
    ]
    assert gaps and min(gaps) >= space_2(projects["card"]) - EPSILON


def test_a_bar_thicker_than_the_inset_stays_clear_of_every_head_at_one_height(
    thick_bars: list[Mapping[str, Any]], projects: Mapping[str, Any]
) -> None:
    """A brand may give the bar any value, and the heads still line up below it."""
    for scene in thick_bars:
        assert_heads_stand_at_one_height(scene)
        gaps = list(gaps_below_top_bars(scene, THICK_BAR))
        assert gaps and min(gaps) >= space_2(projects["card"]) - EPSILON


#: For each component that draws a bar along its left side, the part that draws it and the
#: word of its option `bar` that draws it, None where it always draws one.
LEFT_BARS = {"starter/card": ("bar-left", "left"), "starter/aside": ("bar", None)}


def left_bars(
    scene: Mapping[str, Any],
) -> Iterator[tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]]:
    """Each element of `scene` that draws a bar along its left side, with its bar and its box."""
    for element in elements(scene):
        drawn = LEFT_BARS.get(str(element.get("component")))
        if drawn is None:
            continue
        part, word = drawn
        if word is not None and element["options"]["bar"] != word:
            continue
        prefix = f"{element['id']}/"
        children = {str(child["id"]).removeprefix(prefix): child for child in element["children"]}
        yield element, children[part], children["box"]


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("piece", ["card", "aside"])
def test_a_left_bar_lies_on_the_edge_and_follows_both_rounded_corners(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]],
    projects: Mapping[str, Any],
    piece: str,
    language: str,
) -> None:
    """A left bar is a box down the left edge, as tall as the frame and with the box's
    corners, under the box, which stands the bar's thickness in from the left: the bar is
    what shows between them, so it follows both rounded corners at any size, where a box as
    wide as the bar would be rounded to half its width. It reaches under the box past the
    box's rounded corners."""
    thickness = bar_thickness(projects[piece])
    found = list(left_bars(scenes[(piece, language)]))
    assert found
    for element, bar, box in found:
        order = [child["id"] for child in element["children"]]
        assert order.index(bar["id"]) < order.index(box["id"]), element["id"]
        side = (0.0, 0.0, element["height"])
        assert (bar["x"], bar["y"], bar["height"]) == pytest.approx(side), bar["id"]
        assert bar["rx"] == pytest.approx(box["rx"]), bar["id"]
        assert bar["width"] >= thickness + box["rx"] - EPSILON, bar["id"]
        assert box["x"] == pytest.approx(thickness), box["id"]
        assert box["x"] + box["width"] == pytest.approx(element["width"]), box["id"]


# --- a row's rule -------------------------------------------------------------------------------

#: The edges a brand gives the starter in the tests below: each wider than a pixel of rounding
#: and narrower than the test brand's smallest step of space, so two lines that far apart
#: would nearly line up.
THICK_EDGES = (1.5, 2.0, 3.0)
#: The reference pieces that draw the starter's rows: the row's own and the table's.
ROW_PIECES = ("row", "table")
#: The calls of the checks of boxes on two siblings, such as a row's cells and its rule.
SIBLING_LABELS = ("near-alignment", "box-overlap")


@pytest.fixture(scope="module", params=THICK_EDGES)
def thick_edge(
    request: pytest.FixtureRequest, location: Path, tmp_path_factory: pytest.TempPathFactory
) -> tuple[float, Any, list[Mapping[str, Any]]]:
    """An edge of `THICK_EDGES`, with the check's report on the reference pieces that draw
    rows, under a copy of the test brand that names the starter and gives its edge that
    width (DEC-008 point 4), and their scenes, in each language at each size."""
    edge = float(request.param)
    root = tmp_path_factory.mktemp("thick-edge") / "project"
    shutil.copytree(location, root)
    for folder in (root / "visual" / "pieces").iterdir():
        if folder.name not in ROW_PIECES:
            shutil.rmtree(folder)
    giving_the_starter(root, "1.1.0", "edge", edge)
    computed = []
    for name in ROW_PIECES:
        piece = pl.read_piece(root, "visual", name)
        drawn = pl.Project(piece, piece.lock, pl.Held(root, "visual"))
        for _, result in drawn.scenes(facts=drawn.piece.stand_ins):
            assert result.findings == [], (name, result.findings)
            computed.append(result.scene.to_dict())
    return edge, checks.check(root), computed


def test_a_rows_cells_and_its_rule_draw_no_near_alignment_under_a_thick_edge(
    thick_edge: tuple[float, Any, list[Mapping[str, Any]]],
) -> None:
    """A rule drawn under the cells, the edge's width below their bottom, would stand that
    far from them, which the check reports wherever the edge is wider than a pixel. Drawn
    flush with their bottom, it draws no finding on two siblings, and nothing fails."""
    _, report, _ = thick_edge
    found = [
        (finding.file, finding.where)
        for finding, _ in report.judged
        if finding.code in SIBLING_LABELS
    ]
    assert found == []
    assert box_levels(report.judged) <= {"attention"}
    assert not report.failed()


def test_a_rows_rule_lies_flush_with_its_cells_bottom_and_clear_of_their_text(
    thick_edge: tuple[float, Any, list[Mapping[str, Any]]],
) -> None:
    """The rule is the edge's width, and lies in the room under the cells' text: it ends
    where the cells end, and the row with them, and starts below each text they hold."""
    edge, _, computed = thick_edge
    checked = 0
    for scene in computed:
        for row in elements(scene):
            if row.get("component") != "starter/row":
                continue
            placed = list(frames(row))
            parts = {str(element["id"]): frame for element, frame in placed}
            row_frame = parts[str(row["id"])]
            rule, cells = parts[f"{row['id']}/rule"], parts[f"{row['id']}/cells"]
            texts = [frame for element, frame in placed if element.get("type") == "text"]
            assert rule[3] - rule[1] == pytest.approx(edge), row["id"]
            assert rule[3] == pytest.approx(cells[3]), row["id"]
            assert row_frame[3] == pytest.approx(cells[3]), row["id"]
            assert texts and max(text[3] for text in texts) <= rule[1] + EPSILON, row["id"]
            checked += 1
    assert checked > 0


# --- signs and the legend ----------------------------------------------------------------------


def family_paints(component: Mapping[str, Any]) -> list[str]:
    """The parts of a component, other than a sign part, that paint from its colour family."""
    return [
        name
        for name, part in component["parts"].items()
        if "sign" not in part and any(str(paint).startswith(":colour.") for paint in paints(part))
    ]


def sign_parts(component: Mapping[str, Any]) -> list[str]:
    return [name for name, part in component["parts"].items() if "sign" in part]


#: The components whose concept shows by its sign alone, painted in their family's text with
#: nothing else painted from it: a table's cell, which shows its concept as a card shows its
#: own (the starter's README, *Signs*).
SIGN_ALONE = ["cell"]

#: The components that paint a part from their colour family, each of which draws its
#: concept's sign (DEC-036 point 2), and those that show their concept by their sign alone.
SIGNED = sorted(
    name for name, component in COMPONENTS.items() if family_paints(component) or name in SIGN_ALONE
)


@pytest.mark.parametrize("name", sorted(COMPONENTS))
def test_a_component_that_paints_from_its_family_places_one_sign_part(name: str) -> None:
    """A starter component whose parts paint from its instance's family takes one sign part,
    painted in the family's text, the member a brand makes legible (DEC-036 point 2). A
    component that shows its concept by its sign alone takes one too, and declares a family
    of its own, so it draws only the sign of the concept it names. Any other component that
    paints nothing from a family takes none."""
    component = COMPONENTS[name]
    signs = sign_parts(component)
    if name not in SIGNED:
        assert signs == [], name
        return
    if name in SIGN_ALONE:
        assert not family_paints(component), name
        assert component.get("colour"), name
    assert len(signs) == 1, (name, signs)
    assert component["parts"][signs[0]]["sign"] == {"fill": ":colour.text"}, name


@pytest.mark.parametrize("name", sorted(COMPONENTS))
def test_a_run_painted_from_its_family_draws_its_concepts_sign(name: str) -> None:
    """A text part that paints a run's style from the run's family chooses the run's sign for
    that style, so a run that names a concept with a sign shows it beside its colour; a style
    painted with a shared role chooses none (DEC-036 point 3)."""
    component = COMPONENTS[name]
    for field, words in run_words(component).items():
        for part in component["parts"].values():
            text = part.get("text") or {}
            if text.get("content") != field:
                continue
            fill, sign = text["fill"], text.get("sign", False)
            by_word = isinstance(fill, Mapping) and fill.get("by") == field
            for word in words:
                painted = fill[word] if by_word else fill
                chosen = sign[word] if isinstance(sign, Mapping) else sign
                from_family = any(str(leaf).startswith(":colour.") for leaf in leaves(painted))
                assert chosen is from_family, (name, field, word)


def drawn_signs(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> Iterator[tuple[str, Mapping[str, Any], Mapping[str, Any], dict[str, Any]]]:
    """Each sign a starter component draws in the scenes of `language`: the piece, the
    component's element, the sign's element, and the frame on its page of each element of
    that page, by trace id."""
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        for page in [each for each in elements(scene) if each.get("page")]:
            placed = {str(element["id"]): frame for element, frame in frames(page)}
            drawn = by_id(page)
            for trace_id, element in drawn.items():
                owner = drawn.get(trace_id.rpartition("/")[0], {})
                if element["type"] == "path" and str(owner.get("component", "")).startswith(
                    "starter/"
                ):
                    yield piece, owner, element, placed


@pytest.mark.parametrize("language", LANGUAGES)
def test_each_sign_part_is_drawn_in_the_reference_renders(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """Each component that places a sign part draws it in its reference renders, for the
    test notation's person, whose concept has a sign (DEC-007 point 3)."""
    drawn = {
        str(owner["component"]).removeprefix("starter/")
        for _, owner, _, _ in drawn_signs(scenes, language)
    }
    assert drawn == set(SIGNED)


def overlaps(one: tuple[float, ...], other: tuple[float, ...]) -> bool:
    return (
        one[0] < other[2] - EPSILON
        and other[0] < one[2] - EPSILON
        and one[1] < other[3] - EPSILON
        and other[1] < one[3] - EPSILON
    )


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_sign_lies_within_its_component_clear_of_the_words_it_holds(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """A block's or a web part's sign stands inside it, and no text or component it holds
    lies over the sign, whether it has a head or not. A connector's sign is below."""
    checked = 0
    for piece, owner, sign, placed in drawn_signs(scenes, language):
        if owner["component"] == "starter/connector":
            continue
        frame = placed[str(sign["id"])]
        assert within(frame, placed[str(owner["id"])]), (piece, sign["id"])
        for child in owner.get("children", []):
            if child["type"] in ("text", "group") and child is not sign:
                assert not overlaps(frame, placed[str(child["id"])]), (piece, child["id"])
        checked += 1
    assert checked > 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_connectors_sign_stands_on_its_line_halfway_along_it(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """The sign's centre is the middle of the line's frame, which lies on the route, with
    corners and without."""
    checked = 0
    for (piece, lang), scene in scenes.items():
        if lang != language:
            continue
        for page in [each for each in elements(scene) if each.get("page")]:
            placed = {str(element["id"]): frame for element, frame in frames(page)}
            for line, route, _ in connector_lines(page):
                owner = str(line["id"]).rpartition("/")[0]
                sign = placed.get(f"{owner}/sign")
                if sign is None:
                    continue
                middle = ((sign[0] + sign[2]) / 2, (sign[1] + sign[3]) / 2)
                frame = placed[str(line["id"])]
                assert middle == pytest.approx(
                    ((frame[0] + frame[2]) / 2, (frame[1] + frame[3]) / 2), abs=ROUNDING
                ), (piece, owner)
                assert any(
                    on_stretch(middle, start, end) for start, end in itertools.pairwise(route)
                ), (piece, owner)
                checked += 1
    assert checked >= 2


def on_stretch(point: Point, start: Point, end: Point) -> bool:
    """Whether `point` lies on the straight stretch from `start` to `end`."""
    (x, y), (x1, y1), (x2, y2) = point, start, end
    across = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
    length = math.hypot(x2 - x1, y2 - y1)
    if length == 0 or abs(across) / length > ROUNDING:
        return False
    return min(x1, x2) - ROUNDING <= x <= max(x1, x2) + ROUNDING and (
        min(y1, y2) - ROUNDING <= y <= max(y1, y2) + ROUNDING
    )


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_run_that_names_a_concept_with_a_sign_starts_with_it_in_a_card_and_a_code_block(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """A run of a card's text, and a plain run of a code block's, that names the test
    notation's person draws its sign before its text (DEC-036 point 3)."""
    for piece in ("card", "code"):
        signed = [
            span
            for element in elements(scenes[(piece, language)])
            for line in element.get("lines", [])
            for span in line["spans"]
            if "sign" in span
        ]
        assert signed, piece


#: The test notation's concepts, each with its colour family and whether it has a sign.
NOTATION = {
    name: (concept["colour"], "icon" in concept or "shape" in concept)
    for name, concept in read(TEST_NOTATION / "notation.yaml")["concepts"].items()
}


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_legends_entries_draw_their_concepts_family_and_sign_beside_the_label_content_gives(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """Each entry of the legend under the cards is a tag on its concept's family's fill, with
    its concept's sign where the concept has one, and the label its content gives in the
    language (DEC-036 point 6)."""
    content = read(PIECES / "legend" / f"content.{language}.yaml")
    drawn = by_id(scenes[("legend", language)])
    legend = "deck/slides[under]/visual/under"
    entries = content_at(content, legend)["entries"]
    assert drawn[legend]["component"] == "starter/legend"
    for entry in entries:
        family, has_sign = NOTATION[entry["concept"].removeprefix("test-notation/")]
        held = f"{legend}/entries[{entry['id']}]"
        assert drawn[held]["component"] == "starter/tag"
        assert drawn[f"{held}/box"]["fill"] == f"family.{family}.fill"
        assert drawn[f"{held}/label"]["text"] == entry["label"]
        assert (f"{held}/sign" in drawn) is has_sign, entry["id"]
    assert any(NOTATION[e["concept"].removeprefix("test-notation/")][1] for e in entries)


# --- a table's cell that names a concept ----------------------------------------------------------

#: The row of the cell's reference piece whose cells name the test notation's person, whose
#: concept has a sign: a cell with a head alone, one with a text alone, and one with both.
SIGNED_ROW = "site/pages[cells]/main/rows[signs]"
#: How far two places on a page, each summed from frames, may stray.
PLACED = 0.01


def signs_of(scene: Mapping[str, Any], component: str) -> dict[str, Any]:
    """Each sign the starter's `component` draws in `scene`, by the trace id of the
    component's element."""
    drawn = by_id(scene)
    return {
        trace_id.rpartition("/")[0]: element
        for trace_id, element in drawn.items()
        if element["type"] == "path"
        and drawn.get(trace_id.rpartition("/")[0], {}).get("component") == f"starter/{component}"
    }


def painted(sign: Mapping[str, Any]) -> dict[str, Any]:
    """How a sign is painted, apart from where it stands and the outline it draws there."""
    return {key: sign.get(key) for key in ("type", "fill", "fill-rule", "stroke", "stroke-width")}


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_cell_draws_the_sign_of_the_concept_it_names_as_a_card_draws_its_own(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """A cell that names a concept with a sign draws it, painted as a card's sign for that
    concept, at the end of its head's row, or of its text's first row where it has no head.
    A cell that names no concept draws none, nor does a cell take the sign of the table it
    sits in (DEC-036 point 2)."""
    scene = scenes[("cell", language)]
    signs = signs_of(scene, "cell")
    assert sorted(signs) == [f"{SIGNED_ROW}/cells[{cell}]" for cell in ("both", "head", "text")]
    cards = [
        sign
        for held, sign in signs_of(scenes[("card", language)], "card").items()
        if held.endswith(("items[head]", "items[text]"))
    ]
    assert cards
    [page] = [each for each in elements(scene) if each.get("page")]
    placed = {str(element["id"]): frame for element, frame in frames(page)}
    for held, sign in signs.items():
        assert all(painted(sign) == painted(card) for card in cards), held
        cell, mark = placed[held], placed[str(sign["id"])]
        assert mark[2] == pytest.approx(cell[2], abs=PLACED), held
        row = placed.get(f"{held}/head") or placed[f"{held}/text"]
        if f"{held}/head" in placed:
            heading = max(row[3] - row[1], mark[3] - mark[1])
            middle = (mark[1] + mark[3]) / 2
            assert middle == pytest.approx(row[1] + heading / 2, abs=PLACED), held
        else:
            assert mark[1] == pytest.approx(row[1], abs=PLACED), held


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_check_holds_a_cells_sign_to_the_contrast_a_sign_needs(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]],
    resolved: Mapping[str, tuple[Mapping[str, Any], list[str]]],
    language: str,
) -> None:
    """A cell's sign is measured as a card's is, against the fill under it at WCAG's level
    for other marks (DEC-036 point 8): drawn in its family's text, it holds in every
    combination of the test brand, and painted as the page under it, it fails, once for
    each cell."""
    values, keys = resolved["cell"]
    scene = copy.deepcopy(scenes[("cell", language)])
    assert checks.drawn_contrast(scene, values, keys) == []
    [page] = [each for each in elements(scene) if each.get("page")]
    ground = page["children"][0]["fill"]
    signs = signs_of(scene, "cell")
    for sign in signs.values():
        sign["fill"] = ground
    found = {(each.code, each.where) for each in checks.drawn_contrast(scene, values, keys)}
    assert found == {("contrast-drawn", str(sign["id"])) for sign in signs.values()}


def forced_as_drawn(sign: Mapping[str, Any], values: Mapping[str, Any]) -> tuple[Any, ...]:
    """What the HTML page draws for `sign` alone on a page, and what forced colours give it:
    the drawn element's tag, whether it is clipped to draw an edge inside it, and the page's
    rules under forced colours."""
    alone = {**sign, "x": 0, "y": 0}
    colours = {**FIGURE_COLOURS, str(sign["fill"]): values[str(sign["fill"])]["default"]}
    root = ElementTree.fromstring(draw_html(figure(alone), colours={"default": colours}).document)
    [node] = [node for node in root.iter() if node.get("data-id") == sign["id"]]
    return node.tag, "data-clip" in node.attrib, forced(root)


@pytest.mark.parametrize("language", LANGUAGES)
def test_under_forced_colours_a_cells_sign_takes_what_a_cards_sign_takes(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]],
    resolved: Mapping[str, tuple[Mapping[str, Any], list[str]]],
    language: str,
) -> None:
    """A sign has no rule of its own under forced colours: the HTML page gives it what any
    drawn shape takes (DEC-036 point 4), so a cell's sign takes there what a card's sign for
    the same concept takes."""
    cells = signs_of(scenes[("cell", language)], "cell").values()
    [card] = [
        sign
        for held, sign in signs_of(scenes[("card", language)], "card").items()
        if held.endswith("items[head]")
    ]
    card_values, _ = resolved["card"]
    cell_values, _ = resolved["cell"]
    expected = forced_as_drawn(card, card_values)
    assert expected[1], "a sign with no stroke draws an edge inside it under forced colours"
    for sign in cells:
        assert forced_as_drawn(sign, cell_values) == expected, sign["id"]


# --- the notes of layers, their ties and the connector's weight -------------------------------

#: The lists of notes `layers` draws, each with the side of the stack it stands on and the
#: side of a note that faces the stack.
NOTE_SIDES = {"left-notes": ("left", "right"), "notes": ("right", "left")}
#: Each side of a frame, with the side that faces it across a gap.
FACING = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}


def list_of(trace_id: str) -> str:
    """The list whose item is the element `trace_id`: its last step's name, before the
    item's id."""
    return trace_id.rpartition("/")[2].partition("[")[0]


def note_ties(
    scene: Mapping[str, Any],
) -> Iterator[tuple[Mapping[str, Any], list[Point], str, Mapping[str, Any], Mapping[str, Any]]]:
    """Each tie a `layers` of `scene` draws between one of its notes and one of its levels:
    the tie, the points of its route on its page, the list of its note, and where it meets
    the note and the level, each the end's element and the side it meets."""
    drawn = by_id(scene)
    for page in [each for each in elements(scene) if each.get("page")]:
        for line, route, _ in connector_lines(page):
            met = {end: line["attached"][end] for end in ("start", "end")}
            lists = {end: list_of(str(attached["id"])) for end, attached in met.items()}
            notes = [end for end, listed in lists.items() if listed in NOTE_SIDES]
            levels = [end for end, listed in lists.items() if listed == "levels"]
            if len(notes) != 1 or len(levels) != 1:
                continue
            owner = drawn[ancestors(str(met[notes[0]]["id"]))[-1]]
            if owner.get("component") != "starter/layers":
                continue
            tie = drawn[str(line["id"]).rpartition("/")[0]]
            yield tie, route, lists[notes[0]], met[notes[0]], met[levels[0]]


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_notes_tie_leaves_it_toward_the_stack_and_meets_its_level_on_the_side_facing_it(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """A note of `notes` stands to the right of the stack, and one of `left-notes` to its
    left. The reference renders tie a note only to the levels beside it, or from a note
    alone in its column, so each tie leaves its note by the side that faces the stack, and
    meets its level on the side that faces the note, straight where its route is. Notes on
    both sides are tied."""
    sides = set()
    for (_, lang), scene in scenes.items():
        if lang != language:
            continue
        for tie, route, listed, note, level in note_ties(scene):
            facing = NOTE_SIDES[listed][1]
            assert note["side"] == facing, (tie["id"], note)
            assert level["side"] == FACING[facing], (tie["id"], level)
            if tie["options"]["route"] == "straight":
                assert len(route) == 2, tie["id"]
            sides.add(listed)
    assert sides == set(NOTE_SIDES)


def turn(origin: Point, towards: Point, point: Point) -> float:
    """Which way `point` lies from the line that runs from `origin` to `towards`: above
    zero to its left, below zero to its right, and zero on it."""
    return (towards[0] - origin[0]) * (point[1] - origin[1]) - (towards[1] - origin[1]) * (
        point[0] - origin[0]
    )


def cross(one: tuple[Point, Point], other: tuple[Point, Point]) -> bool:
    """Whether two straight stretches cross each other, each at a point short of its ends."""
    (a, b), (c, d) = one, other
    return turn(c, d, a) * turn(c, d, b) < 0 and turn(a, b, c) * turn(a, b, d) < 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_two_ties_of_a_layers_reference_page_cross(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]], language: str
) -> None:
    """On each page of the layers' reference renders, no two ties cross. On the page of
    leaders, a note tied to the first and the third levels stands on one side of the stack
    and a note tied to the second on the other, where in one column their ties would cross
    in every order of the notes (the starter's README, `layers`)."""
    pages = [each for each in elements(scenes[("layers", language)]) if each.get("page")]
    forks = 0
    for page in pages:
        routes = [route for _, route, _ in connector_lines(page)]
        for one, other in itertools.combinations(routes, 2):
            for first in itertools.pairwise(one):
                for second in itertools.pairwise(other):
                    assert not cross(first, second), (page["id"], first, second)
        ties = list(note_ties({"children": [page]}))
        notes = [str(note["id"]) for _, _, _, note, _ in ties]
        forks += any(notes.count(each) > 1 for each in notes)
    assert forks > 0


@pytest.mark.parametrize("language", LANGUAGES)
def test_each_column_of_notes_stands_on_its_side_of_the_stack_as_tall_as_it(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]],
    projects: Mapping[str, Any],
    language: str,
) -> None:
    """`left-notes` stands at the pattern's left edge and `notes` at its right, each a third
    of the width less the gap, a gap from the stack and as tall as it, and the stack takes
    the rest of the width. A page of the reference renders draws both columns."""
    gap = float(projects["layers"].env.role("starter.gap")["value"])
    both = 0
    for element in elements(scenes[("layers", language)]):
        if element.get("component") != "starter/layers":
            continue
        parts = {str(child["id"]).rpartition("/")[2]: child for child in element["children"]}
        stack, aside = parts["levels"], (element["width"] - gap) / 3
        left, right = parts.get("left-notes"), parts.get("notes")
        start = left["width"] + gap if left is not None else 0.0
        end = element["width"] - (right["width"] + gap if right is not None else 0.0)
        assert stack["x"] == pytest.approx(start, abs=ROUNDING), element["id"]
        assert stack["x"] + stack["width"] == pytest.approx(end, abs=ROUNDING), element["id"]
        for column, x in ((left, 0.0), (right, element["width"] - aside)):
            if column is None:
                continue
            assert column["x"] == pytest.approx(x, abs=ROUNDING), column["id"]
            assert column["width"] == pytest.approx(aside, abs=ROUNDING), column["id"]
            assert (column["y"], column["height"]) == (stack["y"], stack["height"]), column["id"]
        both += left is not None and right is not None
    assert both > 0


#: A piece of `layers` that ties a note to a level beside it and to one far below it, in a
#: column of two notes, and ties a note alone in its column to the top level and the foot.
COLUMNS = bound(
    "content",
    slides=[
        {
            "id": slide,
            "layout": "slide",
            "title": title,
            "visual": {
                "use": "starter/layers",
                "levels": [{"id": f"level-{place}", "head": f"Level {place}"} for place in "1234"],
                listed: notes,
                "ties": [
                    {"id": tie, "from": {"item": f"{listed}[{note}]"}, "to": {"item": level}}
                    for tie, note, level in ties
                ],
            },
        }
        for slide, title, listed, notes, ties in (
            (
                "column",
                "Two notes in one column",
                "notes",
                [{"id": "upper", "head": "Upper"}, {"id": "lower", "head": "Lower"}],
                [
                    ("beside", "upper", "levels[level-1]"),
                    ("below", "upper", "levels[level-4]"),
                    ("lower-beside", "lower", "levels[level-3]"),
                ],
            ),
            (
                "alone",
                "A note alone in its column",
                "left-notes",
                [{"id": "only", "head": "Only"}],
                [("top", "only", "levels[level-1]"), ("foot", "only", "levels[level-4]")],
            ),
        )
    ],
)
#: The side each tie of `COLUMNS` leaves its note by, and the side it meets its level on.
KEPT_SIDES = {
    "column": {
        "beside": ("left", "right"),
        "below": ("bottom", "top"),
        "lower-beside": ("left", "right"),
    },
    "alone": {"top": ("right", "left"), "foot": ("right", "left")},
}


@pytest.fixture(scope="module")
def columns_of_notes(location: Path, tmp_path_factory: pytest.TempPathFactory) -> Mapping[str, Any]:
    """`COLUMNS` drawn as a piece beside the reference pieces, with the layers' piece's
    settings, in English: its scene at the default size."""
    root = tmp_path_factory.mktemp("columns-of-notes") / "project"
    shutil.copytree(location, root)
    folder = root / "visual" / "pieces" / "columns"
    shutil.copytree(
        root / "visual" / "pieces" / "layers", folder, ignore=shutil.ignore_patterns("__pycache__")
    )
    for language in LANGUAGES:
        write(folder / f"content.{language}.yaml", yaml_text(COLUMNS))
    piece = pl.read_piece(root, "visual", "columns")
    drawn = pl.Project(piece, piece.lock, pl.Held(root, "visual"))
    for language, result in drawn.scenes(facts=drawn.piece.stand_ins):
        assert result.findings == [], result.findings
        if language == "en" and result.scene.size_key == keys.DEFAULT_KEY:
            return result.scene.to_dict()
    raise AssertionError("no scene at the default size")


def test_a_notes_tie_to_a_level_not_beside_it_leaves_by_its_foot_as_the_readme_keeps(
    columns_of_notes: Mapping[str, Any],
) -> None:
    """The connector tool leaves each end by the side that faces the other, across where
    the two lie farther apart across than down. So a tie from a note in a column of two to
    a level far below it leaves by the note's foot, toward the note under it, and the
    tie to the level beside it leaves toward the stack. A note alone in its column spans
    the stack, so each of its ties leaves toward the stack. The starter's README names the
    first as kept, under `layers`."""
    found: dict[str, dict[str, tuple[str, str]]] = {}
    for tie, _, _, note, level in note_ties(columns_of_notes):
        slide = str(tie["id"]).split("/")[1].removeprefix("slides[").removesuffix("]")
        found.setdefault(slide, {})[str(tie["id"]).rpartition("[")[2].rstrip("]")] = (
            note["side"],
            level["side"],
        )
    assert found == KEPT_SIDES


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_connectors_weight_gives_its_line_the_width_of_its_role(
    scenes: Mapping[tuple[str, str], Mapping[str, Any]],
    projects: Mapping[str, Any],
    language: str,
) -> None:
    """A `thick` connector's line is as wide as `starter.connector`, and a `thin` one's as
    `starter.leader`, an edge's width at its default, so a leader drawn thin reads lighter
    than a link. The reference renders draw both."""
    env = projects["connector"].env
    widths = {
        "thick": float(env.role("starter.connector")["value"]),
        "thin": float(env.role("starter.leader")["value"]),
    }
    assert widths["thin"] < widths["thick"]
    weights = set()
    for (_, lang), scene in scenes.items():
        if lang != language:
            continue
        for element in elements(scene):
            if element.get("component") != "starter/connector":
                continue
            word = element["options"]["weight"]
            [line] = [child for child in element["children"] if child["type"] == "line"]
            assert line["stroke-width"] == widths[word], element["id"]
            weights.add(word)
    assert weights == set(widths)
