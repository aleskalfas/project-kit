"""A project whose component library shows drawings, for the tests of drawings (visual-communication
DEC-097).

The library `games` holds a top, `cover`, that shows the drawing `lantern.svg` whole, and a top,
`shelf`, that shows it large and once on each card of a list. Two brands draw them: `harbour`
gives the drawing's `sea` the brand's own accent and its `glow` a colour of its own, another in
dark mode, and the test brand gives neither. The drawings are small ones written here, each of a
few shapes: the test's own, never a trial's.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.test_visual_communication_pipeline import released_entry
from tests.visual_communication_project import (
    RELEASED_FOUNDATIONS,
    TEST_BRAND,
    add_library,
    bound,
    copy_library,
    held_versions,
    project,
    version_folder,
    write,
    write_list,
    write_piece,
    yaml_text,
)

#: The colours the lantern's file names.
SEA = "#14788a"
GLOW = "#ffcb4f"

#: What the brand `harbour` gives the glow, in light and in dark mode.
HARBOUR_GLOW = "#c03c28"
HARBOUR_GLOW_DARK = "#28a03c"

#: A round lantern on a clear ground, twice as wide as it is tall, with every kind of paint a
#: drawing takes: a name, a mix of two, and a grey with no name.
LANTERN = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 60">
<title>A lantern</title>
<style>:root{{--sea:{SEA};--glow:{GLOW}}} .rim{{stroke:#333;stroke-width:2}}</style>
<defs><linearGradient id="light"><stop stop-color="var(--glow)"/>
<stop offset="1" stop-color="color-mix(in srgb, var(--glow) 50%, var(--sea))"/>
</linearGradient></defs>
<rect x="10" y="5" width="100" height="50" fill="var(--sea)"/>
<circle class="rim" cx="60" cy="30" r="15" fill="var(--glow)"/>
<rect x="80" y="20" width="20" height="20" fill="url(#light)"/>
</svg>
"""

#: The same with a ground of its own, so the whole picture is solid.
SCENE = LANTERN.replace(
    '<rect x="10"', '<rect width="120" height="60" fill="white"/><rect x="10"', 1
)

PIECE = "spring"
LOCK = {"foundations": "1.0.0", "games": "1.0.0"}
SCHEMES = {"colour-scheme": ["light", "dark"]}
FOLDER = f"visual/pieces/{PIECE}"

#: The outputs the pictures of the cover's drawing, the shelf's and a card's are kept as.
COVER = "games.cover.scene"
SHELF = "games.shelf.scene"
CARD = "games.card.emblem"


def image(file: str, **keys: Any) -> dict[str, Any]:
    return {"image": {"file": file}, **keys}


def component(parts: dict[str, Any], **keys: Any) -> dict[str, Any]:
    """A component of the games library that draws `parts`."""
    return bound(
        "component",
        status="experimental",
        about="A component of a game a test draws.",
        fields={"type": "object", "properties": keys.pop("fields", {})},
        parts=parts,
        **keys,
    )


def top(parts: dict[str, Any], **keys: Any) -> dict[str, Any]:
    """A top of the games library, one page 400 px wide."""
    preferred = {"width": "=100 * @space.1", "height": "=1 * scene.bottom", **keys.pop("size", {})}
    ground = {"box": {"fill": "background"}, "width": "=:width", "height": "=:height"}
    return component(
        {"ground": ground, **parts}, layouts={"page": {"slots": {}}}, preferred=preferred, **keys
    )


CARDS = {
    "type": "array",
    "items": {"type": "object", "properties": {}},
}


def components() -> dict[str, dict[str, Any]]:
    """The games library's components, by name."""
    card = component(
        {"emblem": image("lantern.svg", width="=30 * @space.1")},
        preferred={"height": "=1 * emblem.bottom"},
    )
    cards = {
        "repeat": "cards",
        "draw": "games/card",
        "y": "=scene.bottom",
        "width": "=:width",
        "column": {},
    }
    return {
        "cover": top({"scene": image("lantern.svg", width="=:width")}),
        "card": card,
        "shelf": top(
            {"scene": image("lantern.svg", width="=:width"), "cards": cards},
            fields={"cards": CARDS},
            size={"height": "=1 * cards.bottom"},
        ),
    }


def colour(text: str) -> dict[str, Any]:
    channels = [int(text[at : at + 2], 16) / 255 for at in (1, 3, 5)]
    return {"colorSpace": "srgb", "components": channels}


def harbour(root: Path) -> Path:
    """The brand `harbour`: the test brand under its own name, which names the games library and
    gives the cover's colours."""
    folder = copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    target = version_folder(root, "harbour", "1.0.0", kind="brand")
    target.parent.mkdir(parents=True)
    folder.rename(target)
    library = target / "library.yaml"
    text = library.read_text(encoding="utf-8")
    text = text.replace("name: test-brand", "name: harbour").replace(
        "  - {name: foundations, major: 1}\n",
        "  - {name: foundations, major: 1}\n  - {name: games, major: 1}\n",
    )
    library.write_text(text, encoding="utf-8")
    give(target, "base", {"sea": "{accent}", "glow": colour(HARBOUR_GLOW)})
    give(target, "dark", {"glow": colour(HARBOUR_GLOW_DARK)})
    return target


def give(brand: Path, file: str, values: dict[str, Any], component_: str = "cover") -> None:
    """The brand at `brand` made to give a component's tokens `values`, in a token file."""
    path = brand / "tokens" / f"{file}.tokens.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    tokens = data.setdefault("component", {}).setdefault("games", {}).setdefault(component_, {})
    tokens.update({name: {"$type": "color", "$value": value} for name, value in values.items()})
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def list_games(root: Path, *, released: bool = False) -> None:
    """The list of the libraries, each version the location holds, as `released` says."""
    listed: dict[str, Any] = {}
    for name, version, folder in held_versions(root):
        source = {"kind": "shipped" if name == "foundations" else "project"}
        entry = released_entry(folder, name) if released else {"released": False}
        held = listed.setdefault(name, {"source": source, "versions": {}})
        held["versions"][version] = entry
    write_list(root, listed)


def games_project(tmp_path: Path, *, brand: str = "harbour", **piece: Any) -> Path:
    """A project that holds the games library, both brands, and the piece `spring`, a cover in
    the brand `brand`, with no render yet."""
    root = project(tmp_path)
    copy_library(root, RELEASED_FOUNDATIONS, "foundations", "1.0.0")
    harbour(root)
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    games = add_library(root, "games", "1.0.0", builds_on={"foundations": 1})
    for name, data in components().items():
        write(games / "components" / f"{name}.yaml", yaml_text(data))
    write(games / "pictures" / "lantern.svg", LANTERN)
    list_games(root)
    fields = {"top": "games/cover", "modes": SCHEMES, "exports": [], **piece}
    write_piece(root, PIECE, brand=brand, **fields)
    write(root / FOLDER / "content.en.yaml", yaml_text(bound("content")))
    return root


def drawing_file(root: Path) -> Path:
    return version_folder(root, "games", "1.0.0") / "pictures" / "lantern.svg"
