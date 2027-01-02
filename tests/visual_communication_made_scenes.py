"""A project whose piece opens on a 3D scene that draws its title, for the tests of made 3D scenes
and of asset folders (visual-communication DEC-099, DEC-101).

The piece `harbour` has one component of its own, `view`: an image that shows the 3D scene
`harbour.js`, which reads the brand's accent and shows the model `shared/beacon/beacon.glb`, and a
text, the page's title, that the picture draws. The picture runs past each side of its frame. The
scene, the model and the model's source are small ones written for the tests, committed under
`fixtures/visual-communication/made-scene/`; `pkit visual save-model` wrote the model.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from tests.visual_communication_project import (
    FIXTURES,
    bound,
    copy_library,
    hold_shipped,
    project,
    write,
    write_list,
    write_piece,
    yaml_text,
)

MADE = FIXTURES / "made-scene"
SIZED_BRAND = FIXTURES / "libraries" / "test-brand" / "1.1.0"

PIECE = "harbour"
FOLDER = f"visual/pieces/{PIECE}"
SCENE = "harbour.js"
MODEL = "shared/beacon/beacon.glb"
TITLE = "Harbour lights"

#: The output the 3D scene's picture is kept as, without its language, and in English.
OUTPUT = "piece.view.scene"
ENGLISH = f"{OUTPUT}@en"

#: How far the picture runs past each side of its frame, in px, and the frame's size.
OVERHANG = 40
WIDTH, HEIGHT = 320, 200


def scene_image(**changes: Any) -> dict[str, Any]:
    """The image that shows the 3D scene, with `changes` to what it gives; None takes one out."""
    image = {
        "file": SCENE,
        "roles": ["accent"],
        "models": [MODEL],
        "overhang": f"={OVERHANG // 4} * @space.1",
        **changes,
    }
    return {name: value for name, value in image.items() if value is not None}


def view(
    image: dict[str, Any] | None = None,
    *,
    titled: bool = True,
    width: str = f"={WIDTH // 4} * @space.1",
    height: str = f"={HEIGHT // 4} * @space.1",
) -> dict[str, Any]:
    """The component that shows the 3D scene and its title, `titled` where the picture draws it."""
    text = {"content": "title", "style": "type.title", "fill": "text-primary"}
    return bound(
        "component",
        status="experimental",
        about="The first screen of a test's page.",
        fields={"type": "object", "properties": {"title": {"type": "string"}}},
        layouts={"page": {"slots": {}}},
        preferred={"width": width, "height": height},
        parts={
            "scene": {"image": image or scene_image(), "width": "=:width", "height": "=:height"},
            "title": {
                "text": {**text, **({"drawn-by": "scene"} if titled else {})},
                "x": "=4 * @space.1",
                "y": "=8 * @space.1",
                "width": "=:width - 8 * @space.1",
                "lies-over": ["scene"],
            },
        },
    )


def made_project(
    tmp_path: Path,
    component: dict[str, Any] | None = None,
    *,
    titles: dict[str, str] | None = None,
    model: bool = True,
    **piece: Any,
) -> Path:
    """A project that holds the foundations being built, the test brand that gives sizes, and the
    piece, drafted with its lock, whose titles are `titles` by language, with the model in the
    project's folder of assets where `model`."""
    said = titles or {"en": TITLE}
    root = project(tmp_path)
    copy_library(root, SIZED_BRAND, "test-brand", "1.1.0")
    write_list(
        root,
        {
            "test-brand": {
                "source": {"kind": "project"},
                "versions": {"1.1.0": {"released": False}},
            }
        },
    )
    built = hold_shipped(root, "foundations").version
    fields = {
        "top": "piece/view",
        "languages": list(said),
        "modes": {"device": ["desktop"]},
        "lock": {"foundations": built, "test-brand": "1.1.0"},
        **piece,
    }
    write_piece(root, PIECE, **fields)
    write(root / FOLDER / "components" / "view.yaml", yaml_text(component or view()))
    for language, title in said.items():
        entitle(root, title, language)
    place(root, SCENE, f"{FOLDER}/pictures/{SCENE}")
    if model:
        place(root, "beacon.glb", "visual/assets/beacon/beacon.glb")
    return root


def place(root: Path, fixture: str, rel: str) -> Path:
    """The fixture's file copied into the project at `rel`."""
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(MADE / fixture, target)
    return target


def entitle(root: Path, title: str, language: str = "en") -> None:
    """The piece's title in `language`, written to its content."""
    write(root / FOLDER / f"content.{language}.yaml", yaml_text(bound("content", title=title)))
