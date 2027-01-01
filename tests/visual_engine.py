"""The visual-communication engine in the test's own process, and the in-memory `Env` its
tests read through (#2428).

The engine reads every component, role, colour family, an order's roles, concept, concept's
sign, font and produced picture through one protocol, `Env` (`_lib/env.py`). Its tests stand
in for it with `FakeEnv`, never with the data layer's modules: components come from the test
library's and the foundations' files (read with ruamel's safe loader) or from mappings a
test writes, roles from a mapping of resolved DTCG values, colour families, an order's
roles, concepts and concepts' signs from what a test writes, the font from the test brand's
committed Source Sans Pro, produced pictures from `PictureInfo`s, and picture files from the
test pictures, each read by the capability's reader, by its holder and its bare name. A
component a test needs broken is a mapping in memory, never a file: the repository's
validation reads every bound YAML file under `tests/`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

from tests.in_process import REPO, load

env, formula, layout, text, scene, pictures, drawing_files, svg_drawings, findings, seam = load(
    "visual-communication",
    "env",
    "formula",
    "layout",
    "text",
    "scene",
    "pictures",
    "drawing_files",
    "svg_drawings",
    "findings",
    "plugins.seam",
)

FIXTURES = REPO / "tests" / "fixtures" / "visual-communication" / "libraries"
#: The test pictures, each of an encoding the capability reads or refuses (DEC-025 point 5).
PICTURES = REPO / "tests" / "fixtures" / "visual-communication" / "pictures"
TESTS_LIBRARY = FIXTURES / "tests" / "1.0.0"
FOUNDATIONS = REPO / ".pkit" / "capabilities" / "visual-communication" / "libraries" / "foundations"
FONT = FIXTURES / "test-brand" / "1.0.0" / "fonts" / "SourceSansPro-Regular.otf"
FAMILY = "Source Sans Pro"
SEMIBOLD_FONT = FIXTURES / "test-brand" / "1.0.0" / "fonts" / "SourceSansPro-Semibold.otf"
SEMIBOLD = "Source Sans Pro Semibold"

#: The library versions a fake lock names.
VERSIONS = {"foundations": "1.0.0", "tests": "1.0.0", "lab": "1.0.0"}


def _px(value: float) -> dict[str, Any]:
    return {"value": value, "unit": "px"}


#: The roles the test brand resolves, at the scene's size combination.
ROLES: dict[str, Any] = {
    "space.1": _px(4),
    "space.2": _px(8),
    "space.3": _px(16),
    "space.4": _px(32),
    "stroke.thin": _px(1),
    "size.figure": _px(640),
    "size.slide": _px(1280),
    "font.body": [FAMILY],
    "type.body": {
        "fontFamily": [FAMILY],
        "fontSize": _px(16),
        "fontWeight": 400,
        "letterSpacing": _px(0),
        "lineHeight": 1.4,
    },
    # Measured with the body's one file, which measures every weight of its family.
    "type.heading": {
        "fontFamily": [FAMILY],
        "fontSize": _px(24),
        "fontWeight": 600,
        "letterSpacing": _px(0),
        "lineHeight": 1.2,
    },
}
# The test brand gives the length of a line no value, so it takes the width of a figure, which
# its default aliases (DEC-008 point 2).
ROLES["size.line"] = ROLES["size.figure"]
# The deck's tokens, to which the test brand gives no value, so each takes the shared role its
# default aliases (DEC-035 point 4): the title the heading, the lead the lead type, which the
# test brand gives none either, so it takes the body (DEC-072 point 3), and the step of the
# margin at a page's top and foot the largest step of space, so that margin is two large
# spaces (DEC-082 point 1). So the deck draws as it did before each token.
ROLES["component.foundations.deck.title"] = ROLES["type.heading"]
ROLES["component.foundations.deck.lead"] = ROLES["type.body"]
ROLES["component.foundations.deck.end-margin-step"] = ROLES["space.4"]


#: The roles the tests of runs set runs in, and their fonts. Each weight is a family of its
#: own, as the test brand's heading is, so each run is measured and drawn from its own
#: weight's file (DEC-012 point 4, "A weight's own file"): the body, and the heading
#: in the semibold family.
RUN_ROLES: dict[str, Any] = {
    "type.body": ROLES["type.body"],
    "type.heading": {**ROLES["type.heading"], "fontFamily": [SEMIBOLD]},
}
RUN_FONTS = {FAMILY: FONT, SEMIBOLD: SEMIBOLD_FONT}


def read_components() -> dict[str, dict[str, Any]]:
    """The test library's components and the foundations', by their use."""
    reader = YAML(typ="safe", pure=True)
    found = {}
    for library, folder in (("tests", TESTS_LIBRARY), ("foundations", FOUNDATIONS)):
        for path in sorted((folder / "components").glob("*.yaml")):
            found[f"{library}/{path.stem}"] = reader.load(path.read_text(encoding="utf-8"))
    return found


COMPONENTS = read_components()


def square(tip: tuple[float, float] = (75, 25), size: int = 100) -> Any:
    """A produced output in two variants of one pixel size, with one exposed point."""
    keys = ("colour-scheme.dark", "default")
    return env.PictureInfo(
        variants={
            key: {"file": f"{key}.png", "pixels": {"width": size, "height": size}} for key in keys
        },
        points={"tip": {key: {"x": tip[0], "y": tip[1]} for key in keys}},
    )


@dataclass(frozen=True)
class Order:
    """An order's roles, as the foundations declare them (DEC-032 point 1)."""

    first: str = "family.order.first"
    last: str = "family.order.last"
    text: str = "family.order.text"

    @property
    def roles(self) -> tuple[str, str, str]:
        return (self.first, self.last, self.text)


class FakeEnv:
    """An `Env` in memory. Each argument adds to, or replaces, the defaults. Its colour
    families are none unless `families` gives them, and its concepts none unless
    `concepts` gives them: each `<notation>/<concept>` mapped to its family, or to None for
    a concept its notation cannot read. A notation the piece names is one a concept of
    `concepts` comes from. A concept's sign is none unless `signs` gives it, each
    `<notation>/<concept>` mapped to its outline. Its picture roles are none unless `logos`
    gives them: each role mapped to the file the brand gives it, or to None for none. Its
    foundations declare an order's roles only where `order` gives them."""

    def __init__(
        self,
        components: Mapping[str, Any] | None = None,
        roles: Mapping[str, Any] | None = None,
        fonts: Mapping[str, Path] | None = None,
        pictures: Mapping[str, Any] | None = None,
        families: Mapping[str, Mapping[str, str]] | None = None,
        concepts: Mapping[str, str | None] | None = None,
        files: Mapping[str, Path] | None = None,
        logos: Mapping[str, Path | None] | None = None,
        signs: Mapping[str, Any] | None = None,
        order: Order | None = None,
    ) -> None:
        self.components = {**COMPONENTS, **(components or {})}
        self.roles = {**ROLES, **(roles or {})}
        self.fonts = {FAMILY: FONT} if fonts is None else dict(fonts)
        self.pictures = {"square": square()} if pictures is None else dict(pictures)
        self.families = {name: dict(members) for name, members in (families or {}).items()}
        self.concepts = dict(concepts or {})
        # Each picture file, `<holder>/<bare name>`, and the file that holds its bytes.
        self.files = dict(files or {})
        self.logos = dict(logos or {})
        self.signs = dict(signs or {})
        self.order_roles = order
        self.asked: list[str] = []

    def component(self, use: str) -> dict:
        self.asked.append(f"component {use}")
        return self.components[use]

    def role(self, token_path: str) -> dict:
        self.asked.append(f"role {token_path}")
        return self.roles[token_path]

    def font_file(self, family: str) -> Path:
        self.asked.append(f"font {family}")
        if family not in self.fonts:
            raise env.MissingFont(f"the font family {family!r} has no committed file")
        return self.fonts[family]

    def picture(self, output: str) -> Any:
        self.asked.append(f"picture {output}")
        return self.pictures[output]

    def picture_file(self, holder: str, name: object, *, named: str, where: str) -> Any:
        """A picture file of `files`, read by the capability's reader; a finding on its name
        where `files` holds none, and one on the file where the reader refuses it."""
        self.asked.append(f"picture file {holder}/{name}")
        path = self.files.get(f"{holder}/{name}")
        if not isinstance(name, str) or path is None:
            said = f"{named} names `{name}`, which `{holder}` does not hold in `pictures/`"
            missing = findings.Finding(pictures.MISSING, findings.FAILS, said, where=where)
            return pictures.Judged(None, (missing,))
        try:
            return pictures.Judged(pictures.read(path.read_bytes(), name))
        except pictures.Refused as refused:
            fault = findings.Finding(
                refused.code,
                findings.FAILS,
                refused.message,
                file=f"pictures/{name}",
                fix=refused.fix,
            )
            return pictures.Judged(None, (fault,))

    def drawing(self, holder: str, name: object, *, named: str, where: str) -> Any:
        """A drawing of `files`, read by the capability's reader."""
        self.asked.append(f"drawing {holder}/{name}")
        return drawing_files.Judged(svg_drawings.read(self.files[f"{holder}/{name}"].read_bytes()))

    def picture_role(self, token_path: str) -> Any:
        """The picture of the file `logos` gives the picture role, read by the capability's
        reader; None where it gives none."""
        self.asked.append(f"picture role {token_path}")
        if token_path in self.logos:
            path = self.logos[token_path]
            return None if path is None else pictures.read(path.read_bytes(), path.name)
        if token_path in self.roles:
            raise ValueError(f"the role @{token_path} is not a picture")
        raise KeyError(token_path)

    def family(self, name: str) -> dict[str, str]:
        self.asked.append(f"family {name}")
        return self.families[name]

    def order(self) -> Order | None:
        self.asked.append("order")
        return self.order_roles

    def concept(self, name: str) -> str | None:
        self.asked.append(f"concept {name}")
        if name in self.concepts:
            return self.concepts[name]
        notation, _, concept = name.partition("/")
        if any(known.partition("/")[0] == notation for known in self.concepts):
            raise env.UnknownConcept(
                name, f"the notation `{notation}` holds no concept `{concept}`"
            )
        raise env.UnknownConcept(name, f"the piece names no notation `{notation}`")

    def sign(self, name: str) -> Any:
        self.asked.append(f"sign {name}")
        self.concept(name)  # raises as for an unknown concept
        return self.signs.get(name)

    def library_version(self, library: str) -> str:
        return VERSIONS[library]

    def library_place(self, library: str) -> None:
        return None


def top(parts: Mapping[str, Any], **keys: Any) -> dict[str, Any]:
    """A top component of one page drawing `parts`, as wide as the figure role; `keys`
    add to it or replace its defaults."""
    return {
        "status": "experimental",
        "about": "A top component a test draws.",
        "fields": {"type": "object", "properties": keys.pop("fields", {})},
        "layouts": {"frame": {"slots": {}}},
        "parts": dict(parts),
        "preferred": {"width": "=@size.figure", "height": "=@space.4"},
        **keys,
    }


def block(parts: Mapping[str, Any], **keys: Any) -> dict[str, Any]:
    """A component that is no top component."""
    component = top(parts, **keys)
    del component["layouts"]
    return component


def draw(
    content: Mapping[str, Any] | None = None,
    *,
    use: str = "lab/top",
    language: str = "en",
    facts: Any = None,
    choice: Any = None,
    **environment: Any,
) -> Any:
    """The scene of a piece whose top is `use`, and its findings, its facts filled by `facts`
    or by the stand-ins of a draft, each layout drawn as `choice` says."""
    return scene.compute_scene(
        choice=choice,
        piece="test-piece",
        top=use,
        content=dict(content or {}),
        language=language,
        lock=dict(VERSIONS),
        size_key="default",
        seam_version=seam.SEAM_VERSION,
        env=FakeEnv(**environment),
        facts=facts if facts is not None else layout.stand_ins("draft"),
    )


def frame(result: Any, trace: str) -> tuple[float, float, float, float]:
    """An element's frame in a scene: x, y, width, height."""
    element = result.scene.find(trace)
    assert element is not None, f"no element {trace}"
    props = element.properties
    return props["x"], props["y"], props["width"], props["height"]


def codes(result: Any) -> list[str]:
    """The codes of a scene's findings, in the order found."""
    return [finding.code for finding in result.findings]
