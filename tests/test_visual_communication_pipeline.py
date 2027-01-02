"""The pipeline from a project's files to the engine (visual-communication DEC-002 point 5,
DEC-003 point 9, DEC-004 point 10, DEC-005 point 13): a piece read with its content, or its
own file alone, the lock written into `piece.yaml` with every other byte kept, the `Env` over
the locked libraries, the notations the piece names and its produced pictures, and the
scenes of each language.

It also holds the projects the render, check and export tests draw: `drawing_project`, the
piece `flow`, a figure of the `tests` library's steps whose last step is a callout over the
produced picture `square`; and `system_project`, the piece `system`, a figure of a pattern
whose nodes take their colour family by concept, by the pattern's and by state.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import re
import shutil
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests import visual_communication_producer as producer
from tests.in_process import load
from tests.visual_communication_project import (
    FIXTURES,
    RELEASED_FOUNDATIONS,
    TEST_BRAND,
    TEST_NOTATION,
    TEST_PARTS,
    add_library,
    bound,
    copy_library,
    held_versions,
    importable,
    project,
    write,
    write_list,
    write_piece,
    yaml_text,
)

pl, framing, seam, reading, fingerprint, before_after, copies, svg, exports, layout = load(
    "visual-communication",
    "pipeline",
    "framing",
    "plugins.seam",
    "reading",
    "fingerprint",
    "before_after",
    "copies",
    "plugins.svg",
    "exports",
    "layout",
)

TESTS = FIXTURES / "libraries" / "tests" / "1.0.0"

PIECE = "flow"
OUTPUT = "square"
LOCK = {"foundations": "1.0.0", "test-brand": "1.0.0", "tests": "1.0.0"}
PIECE_FOLDER = f"visual/pieces/{PIECE}"
#: Where the piece's exports lie, local to the clone.
EXPORTS_FOLDER = f".pkit/capabilities/visual-communication/project/local/exports/{PIECE}"

#: The red the callout's picture is painted, as 8-bit RGBA.
RED = (200, 30, 30, 255)

#: A step's text long enough to wrap over many lines in a third of the figure.
LONG = "a long step text that wraps over many lines of its card " * 12


def content(head: str = "Plan the work.", **fields: Any) -> dict[str, Any]:
    """The piece's content: three steps, the last a callout over `square`, and a caption."""
    data = {
        "body": {
            "use": "tests/steps",
            "steps": [
                {"id": "plan", "head": head},
                {"id": "build", "head": "Build it."},
                {
                    "id": "note",
                    "use": "tests/callout",
                    "pictures": [{"id": OUTPUT, "output": OUTPUT}],
                    "label": "Here",
                    "at": {"item": OUTPUT, "point": "tip"},
                },
            ],
        },
        "caption": "The flow.",
    }
    data.update(fields)
    return bound("content", **data)


def write_content(root: Path, language: str = "en", **fields: Any) -> Path:
    return write(root / PIECE_FOLDER / f"content.{language}.yaml", yaml_text(content(**fields)))


def drawing_project(tmp_path: Path, **given: Any) -> Path:
    """`lay_out_drawing` in a project root of its own, in `tmp_path`."""
    return lay_out_drawing(project(tmp_path), **given)


def released_entry(folder: Path, name: str) -> dict[str, Any]:
    """The list's entry of a released version, its fingerprint over its folder as it is."""
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    inputs = fingerprint.library_version_inputs(
        library=name, version=folder.name, folder=folder, files=files
    )
    return {"released": True, "hash": fingerprint.fingerprint(inputs)}


def list_drawing_libraries(root: Path, *, released: bool = False, **more: str) -> None:
    """The list of the three libraries `lay_out_drawing` holds, the shipped foundations, the
    test brand and the `tests` library, and each of `more`, from the source it gives: each
    version the library folder holds of them, as `released` says."""
    sources = {"foundations": "shipped", "test-brand": "project", "tests": "project", **more}
    held = held_versions(root)
    write_list(
        root,
        {
            name: {
                "source": {"kind": kind},
                "versions": {
                    version: released_entry(folder, name) if released else {"released": False}
                    for each, version, folder in held
                    if each == name
                },
            }
            for name, kind in sources.items()
        },
    )


def lay_out_drawing(
    root: Path,
    *,
    lock: Mapping[str, str] | None = LOCK,
    modes: Mapping[str, list[str]] | None = None,
    head: str = "Plan the work.",
    picture: bool = True,
    released: bool | None = None,
    **fields: Any,
) -> Path:
    """The shipped foundations, the test brand and the `tests` library, and the draft `flow`
    laid out in the project at `root`: the figure of `content`, in both colour schemes,
    exported as SVG, which declares the produced output `square` (made by the test producer
    from `accent`, 100 × 100 pixels). Its picture is not written yet (`write_picture`). With
    `picture` false, the piece declares no produced output and its steps hold no callout, so
    no producer is needed to check it. The libraries are listed unreleased, but under a
    final or a published piece's lock, which names released versions alone; `released` says
    otherwise."""
    copy_library(root, RELEASED_FOUNDATIONS, "foundations", "1.0.0")
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    copy_library(root, TESTS, "tests", "1.0.0")
    stays = fields.get("state") in ("final", "published")
    list_drawing_libraries(root, released=stays if released is None else released)
    piece: dict[str, Any] = {
        "modes": dict(modes if modes is not None else {"colour-scheme": ["light", "dark"]}),
        "exports": ["svg"],
    }
    if picture:
        piece["produced"] = {
            OUTPUT: {
                "producer": producer.NAME,
                "inputs": {"fill": "accent"},
                "pixels": {"width": 100, "height": 100},
            }
        }
    if lock is not None:
        piece["lock"] = dict(lock)
    piece.update(fields)
    write_piece(root, PIECE, **piece)
    if picture:
        write_content(root, head=head)
    else:
        steps = content(head=head)["body"]["steps"][:2]
        write_content(root, body={"use": "tests/steps", "steps": steps})
    return root


def write_picture(
    root: Path,
    framing: ModuleType,
    colour: tuple[int, ...] = RED,
    by_variant: Mapping[str, tuple[int, ...]] | None = None,
) -> Path:
    """The callout's picture as `pkit visual produce` keeps it, written directly: a PNG of
    `colour` for each variant, or of the colour `by_variant` gives it, exposing `tip` at
    (75, 25), and its record, with the fingerprint of the files as they are now (the test
    producer registered with the `seam` beside `framing`)."""
    plan = framing.plan(root, "visual", PIECE, OUTPUT)
    folder = root / PIECE_FOLDER / "produced" / OUTPUT
    folder.mkdir(parents=True, exist_ok=True)
    digests = {}
    for key in plan.variants:
        red, green, blue, alpha = (by_variant or {}).get(key, colour)
        data = producer.png(100, 100, (red, green, blue, alpha))
        (folder / f"{key}.png").write_bytes(data)
        digests[key] = reading.sha256(data)
    tip = {key: {"x": 75, "y": 25} for key in plan.variants}
    checked = framing.Checked(digests=digests, points={"tip": tip}, programs={})
    record = folder / "record.yaml"
    record.write_text(framing.record_text(framing.record_of(plan, checked)), encoding="utf-8")
    return record


@pytest.fixture(autouse=True)
def square() -> Any:
    producer.register(seam)
    yield
    seam.unregister(producer.NAME)


def stamped(tmp_path: Path, shows: str = "files", **fields: Any) -> Path:
    """The drawing project without its picture, its body the `tests` library's stamp, which
    shows the facts `shows` asks for."""
    root = drawing_project(tmp_path, picture=False, **fields)
    write_content(root, body={"use": "tests/stamp", "shows": shows})
    return root


def piece_of(root: Path) -> Any:
    return pl.read_piece(root, "visual", PIECE)


def project_of(root: Path) -> Any:
    piece = piece_of(root)
    held = pl.Held(root, "visual")
    return pl.Project(piece, piece.lock, held)


def exported_up_to(root: Path, number: int) -> None:
    """A file of version `number` in the piece's exports folder, so this clone's next export
    takes the number after it."""
    write(root / EXPORTS_FOLDER / f"{PIECE}.v{number}.en.default.svg", "<svg/>")


def filled(monkeypatch: pytest.MonkeyPatch, pipeline: ModuleType) -> list[Any]:
    """Each filling of an export's facts that `pipeline`'s scenes are computed with, from now
    to the end of the test, in order: one for each call of `Project.scenes`."""
    taken: list[Any] = []
    scenes = pipeline.Project.scenes

    def spy(self: Any, *asked: Any, facts: Any) -> Any:
        taken.append(facts)
        return scenes(self, *asked, facts=facts)

    monkeypatch.setattr(pipeline.Project, "scenes", spy)
    return taken


def today() -> str:
    """Today's date, as a scene shows it. A test takes it before and after a run, which may
    cross midnight."""
    return datetime.now(UTC).strftime("%Y-%m-%d")


def stand_ins_of(root: Path) -> Any:
    """What the check's scenes of the piece fill its facts with, read from its own file
    alone, so a fault in its content refuses nothing."""
    return pl.read_piece_file(root, "visual", PIECE).stand_ins


def stand_in_scenes(project: Any) -> list[tuple[str, Any]]:
    """The project's scenes, each with the stand-ins, as the check computes them."""
    return project.scenes(facts=project.piece.stand_ins)


# --- reading a piece ----------------------------------------------------------------------------


def test_a_piece_is_read_with_its_content_in_each_language(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, languages=["en", "cs"])
    write_content(root, "cs", head="Naplánovat.")
    piece = piece_of(root)
    assert piece.top == "foundations/figure"
    assert piece.languages == ["en", "cs"]
    assert piece.lock == LOCK
    assert piece.contents["cs"]["body"]["steps"][0]["head"] == "Naplánovat."
    assert "pkit_schema" not in piece.contents["en"]
    assert piece.exports == ["svg"]
    assert pl.piece_names(root, "visual") == [PIECE]


@pytest.mark.parametrize(
    ("fields", "said"),
    [
        pytest.param(
            {"languages": ["en", "de"]},
            f"{PIECE_FOLDER}/content.de.yaml does not exist: the piece lists the language `de`",
            id="no-content",
        ),
        pytest.param({"top": "figure"}, "`top`: `figure` is no component", id="top"),
        pytest.param({"lock": {"foundations": 1}}, "`lock` is not a mapping", id="lock"),
        pytest.param(
            {"notations": "test-notation"},
            "`notations` is not a list of libraries' names",
            id="notations",
        ),
    ],
)
def test_a_piece_that_cannot_be_read_is_refused_naming_the_file(
    tmp_path: Path, fields: dict[str, Any], said: str
) -> None:
    root = drawing_project(tmp_path, **fields)
    with pytest.raises(pl.Refused) as refused:
        piece_of(root)
    assert said in str(refused.value)


def test_a_pieces_own_file_is_read_with_no_contents_and_needs_no_content_file(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path, languages=["en", "cs"])
    piece = pl.read_piece_file(root, "visual", PIECE)
    assert piece.contents == {}
    assert (piece.top, piece.brand, piece.languages) == (
        "foundations/figure",
        "test-brand",
        ["en", "cs"],
    )
    assert piece.lock == LOCK


def test_a_pieces_own_file_names_the_libraries_it_names_itself_and_none_of_its_contents(
    tmp_path: Path,
) -> None:
    root = system_project(tmp_path)
    piece = pl.read_piece_file(root, "visual", "system")
    assert pl.needed(piece) == ["foundations", "test-brand", "test-notation"]
    root = drawing_project(tmp_path / "flow")
    assert "tests" in pl.needed(piece_of(root))
    assert pl.needed(pl.read_piece_file(root, "visual", PIECE)) == ["foundations", "test-brand"]


@pytest.mark.parametrize(
    ("fields", "said"),
    [
        pytest.param({"top": "figure"}, "`top`: `figure` is no component", id="top"),
        pytest.param({"brand": "No"}, "`brand`: `No` is no library's name", id="brand"),
        pytest.param({"lock": {"foundations": 1}}, "`lock` is not a mapping", id="lock"),
        pytest.param({"languages": []}, "`languages` is not a list", id="languages"),
        pytest.param({"modes": {"a": "b"}}, "`modes` is not a mapping", id="modes"),
        pytest.param({"notations": "x"}, "`notations` is not a list", id="notations"),
    ],
)
def test_a_pieces_own_file_is_checked_as_the_whole_piece_is(
    tmp_path: Path, fields: dict[str, Any], said: str
) -> None:
    root = drawing_project(tmp_path, **fields)
    with pytest.raises(pl.Refused) as refused:
        pl.read_piece_file(root, "visual", PIECE)
    assert said in str(refused.value)


@pytest.mark.parametrize(
    "lock",
    [
        pytest.param({**LOCK, "foundations": "../../x"}, id="version"),
        pytest.param({**LOCK, "../x": "1.0.0"}, id="name"),
    ],
)
def test_a_lock_that_would_lead_out_of_the_library_folder_is_refused_before_any_read(
    tmp_path: Path, lock: dict[str, str]
) -> None:
    root = drawing_project(tmp_path, picture=False)
    piece = piece_of(root)
    with pytest.raises(pl.Refused, match="which is no library at a version"):
        pl.Project(piece, lock, pl.Held(root, "visual"))


@pytest.mark.parametrize(
    ("state", "pinned"), [("draft", True), ("final", False), ("published", False)]
)
def test_a_pin_is_read_of_a_draft_alone(tmp_path: Path, state: str, pinned: bool) -> None:
    assert piece_of(drawing_project(tmp_path, state=state, pinned=True)).pinned is pinned


def test_a_piece_the_location_lacks_is_refused(tmp_path: Path) -> None:
    root = drawing_project(tmp_path)
    with pytest.raises(pl.Refused, match="holds no piece `other`"):
        pl.read_piece(root, "visual", "other")


def test_a_piece_needs_its_brand_its_top_and_each_library_its_content_uses(
    tmp_path: Path,
) -> None:
    assert pl.needed(piece_of(drawing_project(tmp_path))) == ["foundations", "test-brand", "tests"]


def test_a_piece_always_needs_the_foundations_whose_roles_every_piece_reads(
    tmp_path: Path,
) -> None:
    piece = piece_of(drawing_project(tmp_path, top="tests/steps", picture=False))
    assert pl.needed(piece) == ["foundations", "test-brand", "tests"]


def test_a_piece_needs_each_notation_it_names(tmp_path: Path) -> None:
    piece = pl.read_piece(system_project(tmp_path), "visual", "system")
    assert piece.notations == ["test-notation"]
    assert pl.needed(piece) == ["foundations", "test-brand", "test-notation"]


# --- writing the lock ---------------------------------------------------------------------------


PIECE_TEXT = (
    "# A piece.\n"
    "top: foundations/figure  # the top\n"
    "lock:\n"
    "  # moved by render\n"
    "  foundations: 1.0.0\n"
    "\n"
    "state: draft\n"
)


def test_the_lock_replaces_the_block_and_keeps_every_other_byte() -> None:
    written = pl.lock_text(PIECE_TEXT, {"tests": "1.0.0", "foundations": "1.1.0"})
    assert written == (
        "# A piece.\n"
        "top: foundations/figure  # the top\n"
        "lock:\n"
        "  foundations: 1.1.0\n"
        "  tests: 1.0.0\n"
        "\n"
        "state: draft\n"
    )


def test_the_lock_is_added_at_the_end_with_the_files_line_endings_and_mark() -> None:
    text = pl.BOM + "top: foundations/figure\r\nstate: draft"
    assert pl.lock_text(text, {"foundations": "1.0.0"}) == (
        pl.BOM + "top: foundations/figure\r\nstate: draft\r\nlock:\r\n  foundations: 1.0.0\r\n"
    )


def test_a_lock_written_in_flow_style_is_replaced_whole() -> None:
    text = "lock: {foundations: 1.0.0}\nstate: draft\n"
    assert pl.lock_text(text, {"foundations": "1.0.1"}) == (
        "lock:\n  foundations: 1.0.1\nstate: draft\n"
    )


def test_a_lock_that_cannot_be_spliced_as_text_is_refused() -> None:
    text = "? lock\n: {foundations: 1.0.0}\nstate: draft\n"
    with pytest.raises(pl.Refused, match="cannot take the lock as text"):
        pl.lock_text(text, {"foundations": "1.0.0"})


def test_the_lock_it_holds_gives_no_new_bytes(tmp_path: Path) -> None:
    root = drawing_project(tmp_path)
    assert pl.locked(piece_of(root), LOCK) is None
    assert pl.locked(piece_of(root), {**LOCK, "tests": "1.0.0"}) is None


# --- the Env ------------------------------------------------------------------------------------


def test_the_env_reads_the_produced_picture_from_its_record(tmp_path: Path) -> None:
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    project = project_of(root)
    picture = project.env.picture(OUTPUT)
    assert sorted(picture.variants) == ["colour-scheme.dark", "default"]
    assert picture.variants["default"] == {
        "file": "default.png",
        "pixels": {"width": 100, "height": 100},
    }
    assert picture.points == {
        "tip": {"colour-scheme.dark": {"x": 75, "y": 25}, "default": {"x": 75, "y": 25}}
    }
    [(_, result)] = project.scenes(facts=project.piece.stand_ins)
    image = "figure/body/steps[note]/pictures[square]/image"
    assert project.env.handed(result.scene.to_dict(), "colour-scheme.dark") == {
        image: seam.Shown(
            root / PIECE_FOLDER / "produced" / OUTPUT / "colour-scheme.dark.png", seam.PNG
        )
    }


def test_a_missing_picture_is_kept_with_why_and_never_a_crash(tmp_path: Path) -> None:
    root = drawing_project(tmp_path)
    project = project_of(root)
    with pytest.raises(KeyError):
        project.env.picture(OUTPUT)
    assert project.env.missing == {
        OUTPUT: f"{PIECE_FOLDER}/produced/{OUTPUT}/record.yaml does not exist: the picture "
        f"was never produced"
    }
    [(_, result)] = project.scenes(facts=project.piece.stand_ins)
    assert [f.code for f in result.findings if f.code == "missing-picture"] == ["missing-picture"]


def test_a_record_naming_a_missing_variant_file_is_a_missing_picture(tmp_path: Path) -> None:
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    (root / PIECE_FOLDER / "produced" / OUTPUT / "default.png").unlink()
    project = project_of(root)
    with pytest.raises(KeyError):
        project.env.picture(OUTPUT)
    assert (
        "names the variant `default` file `default.png`, which is missing"
        in (project.env.missing[OUTPUT])
    )


def test_a_project_has_a_scene_per_language_and_a_key_per_combination(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, languages=["en", "cs"])
    write_content(root, "cs")
    write_picture(root, framing)
    project = project_of(root)
    assert project.keys == ["default", "colour-scheme.dark"]
    scenes = project.scenes(facts=project.piece.stand_ins)
    assert [language for language, _ in scenes] == ["en", "cs"]
    assert all(result.scene.to_dict()["size-key"] == "default" for _, result in scenes)
    assert all(result.findings == [] for _, result in scenes)


def test_a_lock_naming_a_version_not_held_is_refused(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, lock={**LOCK, "test-brand": "2.0.0"})
    with pytest.raises(pl.Refused, match=r"names `test-brand@2\.0\.0`, which the project"):
        project_of(root)


# --- a piece on a size axis (DEC-004 points 2 and 3, DEC-005 point 6) ---------------------------

#: The size axis the size tests add, in two modes, to the foundations they hold: their
#: release 1.0.0, which declares none, so each test adds it to its own copy.
DEVICE = "device: {kind: size, modes: [desktop, phone], default: desktop}"

#: The key of the phone, the mode of `device` that is not its default.
PHONE = "device.phone"

#: What the test brand gives a phone, unless a test says otherwise: a figure half as wide,
#: and half the space inside a card.
NARROW: dict[str, Any] = {
    "size": {"$type": "dimension", "figure": {"$value": {"value": 480, "unit": "px"}}},
    "space": {"$type": "dimension", "2": {"$value": {"value": 4, "unit": "px"}}},
}

#: A step's head that fits a desktop's card on one line, and wraps in a phone's.
WRAPS = "Plan the work, then check it with the whole team."

#: A word wider than a phone's card, which a desktop's card holds.
PHONE_WIDE = "Supercalifragilisticexpialidocious"

#: A word wider than a card on either device.
EVERY_WIDE = PHONE_WIDE * 3


def add_device(root: Path, phone: Mapping[str, Any] = NARROW, foundations: str = "1.0.0") -> None:
    """The size axis `device` on the foundations the project holds at `foundations`, which
    the test brand varies: its mode `phone` gives the tokens of `phone`, from a token file
    of its own."""
    roles = root / f"visual/libraries/standard/foundations/{foundations}/roles.yaml"
    text = roles.read_text(encoding="utf-8")
    roles.write_text(text.replace("axes:\n", f"axes:\n  {DEVICE}\n", 1), encoding="utf-8")
    brand = root / "visual/libraries/test-brand/brand/1.0.0"
    write(brand / "tokens" / "phone.tokens.json", json.dumps(phone, indent=2))
    resolver = brand / "test-brand.resolver.json"
    data = json.loads(resolver.read_text(encoding="utf-8"))
    phone_file = [{"$ref": "tokens/phone.tokens.json"}]
    data["modifiers"]["device"] = {
        "contexts": {"desktop": [], "phone": phone_file},
        "default": "desktop",
    }
    data["resolutionOrder"].append({"$ref": "#/modifiers/device"})
    resolver.write_text(json.dumps(data, indent=2), encoding="utf-8")


def on_devices(tmp_path: Path, head: str = "Plan the work.", **fields: Any) -> Path:
    """The drawing project without its picture, drawn on both devices unless `fields` name
    its modes, the axis `device` added."""
    fields.setdefault("modes", {"device": ["desktop", "phone"]})
    root = drawing_project(tmp_path, picture=False, head=head, **fields)
    add_device(root)
    return root


def two_steps(head: str) -> dict[str, Any]:
    """The body of the drawing project without its picture, its first step's head `head`."""
    return {"use": "tests/steps", "steps": content(head)["body"]["steps"][:2]}


def test_a_piece_on_a_size_axis_has_a_scene_for_each_language_and_size_key(
    tmp_path: Path,
) -> None:
    root = on_devices(tmp_path, languages=["en", "cs"])
    write_content(root, "cs", body=two_steps("Naplánovat."))
    project = project_of(root)
    assert project.keys == project.size_keys == ["default", PHONE]
    scenes = project.scenes(facts=project.piece.stand_ins)
    assert [(language, made.scene.to_dict()["size-key"]) for language, made in scenes] == [
        ("en", "default"),
        ("en", PHONE),
        ("cs", "default"),
        ("cs", PHONE),
    ]
    assert all(made.findings == [] for _, made in scenes)
    asked = project.scenes(["cs"], [PHONE], facts=project.piece.stand_ins)
    assert [(language, made.scene.size_key) for language, made in asked] == [("cs", PHONE)]


def test_each_scene_reads_the_roles_at_its_key_and_a_text_takes_the_height_it_needs(
    tmp_path: Path,
) -> None:
    root = on_devices(tmp_path, head=WRAPS)
    [(_, desktop), (_, phone)] = stand_in_scenes(project_of(root))

    def found(trace: str) -> tuple[Any, Any]:
        """The element at `trace` in the desktop's scene, then in the phone's."""
        both = desktop.scene.find(trace), phone.scene.find(trace)
        assert None not in both
        return both

    top, head = found("figure"), found("figure/body/steps[plan]/head")
    assert [each.properties["width"] for each in top] == [960.0, 480.0]
    assert top[0].sources["width"] == top[1].sources["width"] == "role:size.figure"
    assert [each.properties["x"] for each in head] == [8.0, 4.0]
    assert head[0].sources["x"] == "role:space.2"
    assert head[0].properties["width"] > head[1].properties["width"]
    [one], lines = head[0].properties["lines"], head[1].properties["lines"]
    assert len(lines) > 1
    texts = [each.properties for each in head]
    assert [text["measured-height"] for text in texts] == [
        text["line-height"] * len(text["lines"]) for text in texts
    ]
    assert head[1].properties["height"] == texts[1]["measured-height"]
    card = found("figure/body/steps[plan]")
    assert card[1].properties["height"] > card[0].properties["height"]
    assert one["text"] == WRAPS


def test_a_piece_on_a_size_and_a_value_axis_draws_four_combinations_from_two_scenes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = on_devices(
        tmp_path, modes={"colour-scheme": ["light", "dark"], "device": ["desktop", "phone"]}
    )
    project = project_of(root)
    dark = "colour-scheme.dark"
    assert project.keys == ["default", dark, PHONE, f"{dark}+{PHONE}"]
    results = project.scenes(facts=project.piece.stand_ins)
    assert [made.scene.size_key for _, made in results] == ["default", PHONE]
    drawn = {key: made.pages[0].svg for _, (key,), made in pl.drawn(project, results, "svg")}
    assert list(drawn) == project.keys
    widths = {key: re.findall(r'<svg [^>]*width="([0-9.]+)"', text) for key, text in drawn.items()}
    assert widths == {"default": ["960"], dark: ["960"], PHONE: ["480"], f"{dark}+{PHONE}": ["480"]}
    document = project.values()
    for key, text in drawn.items():
        assert f'data-key="{key}"' in text
        assert hex_of(pl.colours_at(document, key)["background"]) in text
    assert hex_of(pl.colours_at(document, dark)["background"]) != hex_of(
        pl.colours_at(document, "default")["background"]
    )


def test_a_piece_on_no_size_axis_is_computed_and_drawn_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A brand's size axis that the piece names no mode of changes no byte of its scenes or
    its previews."""
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path)
    write_picture(root, framing)

    def computed() -> tuple[list[str], dict[str, str]]:
        scenes = [json.dumps(made.scene.to_dict()) for _, made in stand_in_scenes(project_of(root))]
        return scenes, previews_of(root)

    before = computed()
    add_device(root)
    assert project_of(root).size_keys == ["default"]
    assert computed() == before


# --- a shape that follows a size (DEC-021 points 3 to 5) ---------------------------------------

#: Yes on a desktop and no on a phone, and the other way round.
ON_DESKTOP = {"by": ":device", "desktop": True, "phone": False}
ON_PHONE = {"by": ":device", "desktop": False, "phone": True}

#: The piece's own pattern: its steps along a row on a desktop and down a column on a
#: phone, both drawn by the `tests` library's card, and a note below them on a desktop
#: alone, which a desktop places a space further in.
FLIP = bound(
    "component",
    status="experimental",
    about="The steps of a flow along a row on a desktop and down a column on a phone.",
    fields={
        "type": "object",
        "required": ["steps"],
        "properties": {
            "steps": {"type": "array", "items": {"type": "object"}},
            "note": {"type": "string", "x-pkit-prose": True},
        },
    },
    parts={
        "across": {
            "repeat": "steps",
            "draw": "tests/card",
            "when": ON_DESKTOP,
            "width": "=:width",
            "row": {"gap": "=@space.2", "sizes": "equal", "align-items": "stretch"},
        },
        "down": {
            "repeat": "steps",
            "draw": "tests/card",
            "when": ON_PHONE,
            "width": "=:width",
            "column": {"gap": "=@space.2"},
        },
        "note": {
            "text": {"content": "note", "style": "type.body", "fill": "text-primary"},
            "when": {"by": ":device", "desktop": "note", "phone": False},
            "x": {"by": ":device", "desktop": "=@space.2", "phone": "=@space.1"},
            "y": "=across.bottom + down.bottom",
            "width": "=:width - 2 * @space.2",
        },
    },
    preferred={"height": "=note.bottom"},
)


def flipping(tmp_path: Path, **fields: Any) -> Path:
    """The drawing project on both devices unless `fields` name its modes, its body the
    piece's own pattern `FLIP`, its steps the drawing's first two, and its note."""
    root = on_devices(tmp_path, **fields)
    write(root / PIECE_FOLDER / "components" / "flip.yaml", yaml_text(FLIP))
    steps = content()["body"]["steps"][:2]
    write_content(root, body={"use": "piece/flip", "steps": steps, "note": "Read it."})
    return root


def test_a_pieces_own_pattern_lays_its_steps_along_a_row_on_a_desktop_and_down_a_phone(
    tmp_path: Path,
) -> None:
    [(_, desktop), (_, phone)] = stand_in_scenes(project_of(flipping(tmp_path)))

    assert desktop.findings == phone.findings == []
    across = [desktop.scene.find(f"figure/body/across[{step}]") for step in ("plan", "build")]
    down = [phone.scene.find(f"figure/body/down[{step}]") for step in ("plan", "build")]
    assert None not in across and None not in down
    assert [each.properties["y"] for each in across if each] == [0.0, 0.0]
    assert [each.properties["x"] for each in down if each] == [0.0, 0.0]
    assert across[1] and across[1].properties["x"] > 0
    assert down[1] and down[1].properties["y"] > 0
    note = desktop.scene.find("figure/body/note")
    assert note is not None and note.sources["x"] == "size:device"
    assert phone.scene.find("figure/body/note") is None
    assert phone.scene.find("figure/body/across") is None


def test_a_switch_by_a_value_axis_is_refused_at_each_size_alike(
    tmp_path: Path,
) -> None:
    """A switch by a size reads the foundations' size axes, whatever the piece names; one
    that reads a value axis is refused, at each key alike."""
    root = flipping(tmp_path)
    changed = json.loads(json.dumps(FLIP))
    changed["parts"]["note"]["x"] = {"by": ":colour-scheme", "light": "=@space.2"}
    write(root / PIECE_FOLDER / "components" / "flip.yaml", yaml_text(changed))

    found = [made.findings for _, made in stand_in_scenes(project_of(root))]

    assert [[f.code for f in each] for each in found] == [["size-switch"], ["size-switch"]]
    assert found[0][0].message == found[1][0].message
    assert "the size axes: `:device`" in found[0][0].message


def test_under_a_brand_that_gives_no_size_a_pattern_draws_the_shape_of_the_default(
    tmp_path: Path,
) -> None:
    """The foundations declare `device` and the brand gives no size (DEC-021 point 2), so the
    piece names none and has one key. Its pattern reads the axis's default there, and its
    switches by the size are no fault (DEC-021 point 3)."""
    root = flipping(tmp_path, modes={})
    resolver = root / "visual/libraries/test-brand/brand/1.0.0/test-brand.resolver.json"
    data = json.loads(resolver.read_text(encoding="utf-8"))
    del data["modifiers"]["device"]
    data["resolutionOrder"].remove({"$ref": "#/modifiers/device"})
    resolver.write_text(json.dumps(data, indent=2), encoding="utf-8")
    project = project_of(root)

    [(_, made)] = stand_in_scenes(project)

    assert "device" not in project.brand.axes
    assert project.keys == ["default"]
    assert made.findings == []
    assert made.scene.find("figure/body/across[plan]") is not None
    assert made.scene.find("figure/body/down") is None


# --- a notation's concepts ----------------------------------------------------------------------

#: A pattern of the piece's own: the parts of a system in a row, each drawn by a node in
#: the family `orange` unless its concept or its state says otherwise.
PATTERN = bound(
    "component",
    status="experimental",
    about="The parts of a system in a row, each drawn by a node.",
    fields={
        "type": "object",
        "required": ["items"],
        "properties": {"items": {"type": "array", "items": {"type": "object"}}},
    },
    parts={
        "items": {
            "repeat": "items",
            "draw": "piece/node",
            "colour": "orange",
            "width": "=:width",
            "row": {"gap": "=@space.2", "sizes": "equal", "align-items": "stretch"},
        }
    },
    preferred={"height": "=items.height"},
)

#: One part of a system: its name on a box, both painted from its colour family.
NODE = bound(
    "component",
    status="experimental",
    about="One part of a system, its name on a box of its colour family.",
    fields={
        "type": "object",
        "required": ["name"],
        "properties": {"name": {"type": "string", "x-pkit-prose": True}},
    },
    states={"failing": {"colour": "red"}},
    parts={
        "box": {
            "box": {"fill": ":colour.fill", "stroke": ":colour.line"},
            "width": "=:width",
            "height": "=:height",
        },
        "name": {
            "text": {"content": "name", "style": "type.body", "fill": ":colour.text"},
            "x": "=@space.2",
            "y": "=@space.2",
            "width": "=:width - 2 * @space.2",
        },
    },
    preferred={"height": "=name.bottom + @space.2"},
)

#: The nodes of the pattern: a person by its concept, a service by the pattern's family, a
#: queue by its state, and a store whose state changes its concept's family.
NODES = [
    {"id": "user", "name": "User", "concept": "test-notation/person"},
    {"id": "api", "name": "API"},
    {"id": "queue", "name": "Queue", "state": "failing"},
    {"id": "store", "name": "Store", "concept": "test-notation/store", "state": "failing"},
]


def system_project(tmp_path: Path) -> Path:
    """The foundations, the test brand and the test notation, listed unreleased, and the
    draft `system`: a figure of the pattern over `NODES`, in both colour schemes."""
    root = project(tmp_path)
    copy_library(root, RELEASED_FOUNDATIONS, "foundations", "1.0.0")
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    copy_library(root, TEST_NOTATION, "test-notation", "1.0.0")
    unreleased = {"1.0.0": {"released": False}}
    write_list(
        root,
        {
            "foundations": {"source": {"kind": "shipped"}, "versions": unreleased},
            "test-brand": {"source": {"kind": "project"}, "versions": unreleased},
            "test-notation": {"source": {"kind": "project"}, "versions": unreleased},
        },
    )
    write_piece(
        root,
        "system",
        notations=["test-notation"],
        modes={"colour-scheme": ["light", "dark"]},
        lock={"foundations": "1.0.0", "test-brand": "1.0.0", "test-notation": "1.0.0"},
    )
    folder = root / "visual" / "pieces" / "system"
    write(folder / "components" / "pattern.yaml", yaml_text(PATTERN))
    write(folder / "components" / "node.yaml", yaml_text(NODE))
    body = {"use": "piece/pattern", "items": NODES}
    write(folder / "content.en.yaml", yaml_text(bound("content", body=body, caption="A system.")))
    return root


def hex_of(colour: Mapping[str, Any]) -> str:
    """An sRGB colour of the values document, as its hex code."""
    return "#" + "".join(f"{round(c * 255):02x}" for c in colour["components"])


def test_a_node_takes_its_concept_s_family_else_its_list_s_and_its_state_changes_either(
    tmp_path: Path,
) -> None:
    root = system_project(tmp_path)
    piece = pl.read_piece(root, "visual", "system")
    project = pl.Project(piece, piece.lock, pl.Held(root, "visual"))

    [(_, result)] = project.scenes(facts=project.piece.stand_ins)

    assert result.findings == []
    painted = {}
    for node in NODES:
        trace = f"figure/body/items[{node['id']}]"
        box, name = result.scene.find(f"{trace}/box"), result.scene.find(f"{trace}/name")
        assert box is not None and name is not None
        [[run]] = name.properties["paragraphs"]
        assert box.sources["fill"] == box.sources["stroke"] == run["sources"]["fill"]
        painted[node["id"]] = (box.properties["fill"], box.sources["fill"])
    assert painted == {
        "user": ("family.purple.fill", "content:body.items[user].concept"),
        "api": ("family.orange.fill", "default:piece/pattern"),
        "queue": ("family.red.fill", "content:body.items[queue].state"),
        "store": ("family.red.fill", "content:body.items[store].state"),
    }
    document = project.values()
    resolved = {
        key: {
            family: [hex_of(pl.colours_at(document, key)[f"family.{family}.{member}"])
                     for member in ("fill", "line", "text")]
            for family in ("purple", "orange", "red")
        }
        for key in project.keys
    }  # fmt: skip
    assert resolved == {
        "default": {
            "purple": ["#fbefff", "#8250df", "#512a97"],
            "orange": ["#fff1e5", "#bc4c00", "#762c00"],
            "red": ["#ffebe9", "#cf222e", "#82071e"],
        },
        "colour-scheme.dark": {
            "purple": ["#3c1e70", "#a371f7", "#e2c5ff"],
            "orange": ["#5a1e02", "#db6d28", "#ffc680"],
            "red": ["#67060c", "#f85149", "#ffc1ba"],
        },
    }


def test_a_node_shows_the_sign_of_the_concept_whose_colour_it_takes(tmp_path: Path) -> None:
    """A node's sign part draws the sign of the concept whose family it takes: the person's
    icon, which the test notation holds, and the store's shape, which the foundations
    declare, beside the family its state gives (DEC-036 points 1 and 2). The API takes the
    pattern's family, and the queue its state's, so neither draws one. Each node is 226 px
    wide, so its sign's frame lies 202 px from its left, 16 px a side."""
    root = system_project(tmp_path)
    folder = root / "visual" / "pieces" / "system"
    sign = {"fill": ":colour.line"}
    corner = {"x": "=:width - 3 * @space.2", "y": "=@space.2", "width": "=2 * @space.2"}
    parts = {**NODE["parts"], "sign": {"sign": sign, **corner, "height": "=2 * @space.2"}}
    write(folder / "components" / "node.yaml", yaml_text({**NODE, "parts": parts}))
    square = {"d": "M 3 3 H 21 V 21 H 3 Z", "fill-rule": "nonzero", "square": 24}
    roles = root / "visual" / "libraries" / "standard/foundations" / "1.0.0" / "roles.yaml"
    write(roles, yaml_text({**reading.read_yaml(roles), "shapes": {"square": square}}))
    notation = root / "visual" / "libraries" / "test-notation/notation" / "1.0.0" / "notation.yaml"
    concepts = reading.read_yaml(notation)["concepts"]
    concepts["store"] = {"colour": "green", "shape": "square"}
    write(notation, yaml_text(bound("notation", concepts=concepts)))
    piece = pl.read_piece(root, "visual", "system")
    project = pl.Project(piece, piece.lock, pl.Held(root, "visual"))

    [(_, result)] = project.scenes(facts=project.piece.stand_ins)

    assert result.findings == []
    drawn = {}
    for node in NODES:
        found = result.scene.find(f"figure/body/items[{node['id']}]/sign")
        if found is not None:
            assert found.type == "path"
            drawn[node["id"]] = (
                found.properties["d"].split(" C ")[0],
                found.properties["fill"],
                found.sources["d"],
            )
    assert drawn == {
        "user": ("M 210 9.33", "family.purple.line", "content:body.items[user].concept"),
        "store": (
            "M 204 10 L 216 10 L 216 22 L 204 22 Z",
            "family.red.line",
            "content:body.items[store].concept",
        ),
    }


# --- the findings record's key and the YAML a command writes ------------------------------------


def test_the_findings_key_changes_with_the_content_and_not_with_other_files(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path)

    def key() -> dict[str, Any]:
        piece = piece_of(root)
        sources = pl.findings_key_sources(root, pl.Held(root, "visual"), piece, piece.lock, [], {})
        return fingerprint.fingerprint(fingerprint.findings_key_inputs(**sources))

    first = key()
    write(root / "README.md", "Unrelated.\n")
    assert key() == first
    write_content(root, head="Plan the work again.")
    assert key() != first


def test_yaml_text_writes_a_header_and_no_alias() -> None:
    shared = {"x": 1}
    text = pl.yaml_text({"a": shared, "b": shared}, "One.\nTwo.")
    assert text == "# One.\n# Two.\n\na:\n  x: 1\nb:\n  x: 1\n"
    assert reading.load_yaml(text) == {"a": {"x": 1}, "b": {"x": 1}}


# --- a library's own roles (DEC-008) -----------------------------------------------------------


def parts_project(tmp_path: Path, warning: bool = False) -> Path:
    """The foundations, the test brand and the test library with roles of its own, listed
    unreleased, and the draft `tags`: a figure of the library's tag, under a lock of the
    three; with `warning`, the tag paints its label with the library's warning, which has
    no default and which the test brand, naming no library, leaves with no value."""
    root = project(tmp_path)
    copy_library(root, RELEASED_FOUNDATIONS, "foundations", "1.0.0")
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    parts = copy_library(root, TEST_PARTS, "test-parts", "1.0.0")
    if warning:
        tag = parts / "components" / "tag.yaml"
        tag.write_text(
            tag.read_text(encoding="utf-8").replace(
                "fill: test-parts.note", "fill: test-parts.warning"
            ),
            encoding="utf-8",
        )
    unreleased = {"1.0.0": {"released": False}}
    write_list(
        root,
        {
            "foundations": {"source": {"kind": "shipped"}, "versions": unreleased},
            "test-brand": {"source": {"kind": "project"}, "versions": unreleased},
            "test-parts": {"source": {"kind": "project"}, "versions": unreleased},
        },
    )
    write_piece(
        root,
        "tags",
        modes={"colour-scheme": ["light", "dark"]},
        lock={"foundations": "1.0.0", "test-brand": "1.0.0", "test-parts": "1.0.0"},
    )
    body = {"use": "test-parts/tag", "label": "Ready"}
    content = bound("content", body=body, caption="A tag.")
    write(root / "visual" / "pieces" / "tags" / "content.en.yaml", yaml_text(content))
    return root


def tags_project(root: Path) -> Any:
    piece = pl.read_piece(root, "visual", "tags")
    return pl.Project(piece, piece.lock, pl.Held(root, "visual"))


def test_a_project_reads_the_own_roles_of_each_library_it_locks(tmp_path: Path) -> None:
    project = tags_project(parts_project(tmp_path))
    # The foundations lie among them for their components' tokens (DEC-035 point 1), and so
    # does the brand, for its own components' tokens, with no own role (DEC-044 point 1).
    assert set(project.scope.libraries) == {"foundations", "test-brand", "test-parts"}
    assert project.scope.libraries["foundations"].roles == {}
    assert project.scope.libraries["test-brand"].brand
    assert project.scope.libraries["test-brand"].roles == {}
    assert project.foundations is project.scope.foundations
    assert project.brand.scope is project.scope
    assert [finding.code for finding in project.scope.findings] == ["role-brand-only"]


def test_a_part_reading_a_librarys_roles_draws_them_at_their_defaults(tmp_path: Path) -> None:
    project = tags_project(parts_project(tmp_path))
    [(_, result)] = project.scenes(facts=project.piece.stand_ins)
    assert result.findings == []
    box = result.scene.find("figure/body/box")
    label = result.scene.find("figure/body/label")
    assert box is not None and label is not None
    assert box.properties["fill"] == "component.test-parts.tag.fill"
    [[run]] = label.properties["paragraphs"]  # a text's paint lies in its runs
    assert run["fill"] == "test-parts.note"
    assert project.env.role("test-parts.gap") == project.env.role("space.2")
    # The tag's own token takes its default, the library's paper (DEC-035 point 4).
    token = project.env.role("component.test-parts.tag.fill")
    assert token == project.env.role("test-parts.paper") == project.env.role("background")


def test_the_values_document_holds_each_role_of_a_locked_library_at_its_default(
    tmp_path: Path,
) -> None:
    project = tags_project(parts_project(tmp_path))
    document = project.values()
    held = document["tokens"]
    assert held["test-parts.note"] == {**held["text-primary"]}
    assert held["test-parts.gap"]["type"] == "dimension"
    assert "test-parts.warning" not in held
    assert document["lock"]["test-parts"] == "1.0.0"
    assert (
        pl.colours_at(document, "colour-scheme.dark")["test-parts.paper"]
        == (pl.colours_at(document, "colour-scheme.dark")["background"])
    )


def test_a_role_with_no_value_under_the_brand_is_none_to_the_engine_or_the_document(
    tmp_path: Path,
) -> None:
    project = tags_project(parts_project(tmp_path, warning=True))
    with pytest.raises(KeyError) as raised:
        project.env.role("test-parts.warning")
    assert type(raised.value).__name__ == "RoleWithoutValue"
    with pytest.raises(KeyError) as raised:
        project.env.role("test-parts.nothing")
    assert type(raised.value).__name__ == "UnknownRole"
    [(_, result)] = project.scenes(facts=project.piece.stand_ins)
    label = result.scene.find("figure/body/label")
    assert label is not None
    [[run]] = label.properties["paragraphs"]
    assert run["fill"] == "test-parts.warning"
    assert "test-parts.warning" not in project.values()["tokens"]


# --- whether versions fit the piece as its lock does (DEC-003 point 8, DEC-010 point 2, DEC-011
# --- point 4) -----------------------------------------------------------------------------------

#: The two libraries the fit of a draft's versions is judged with: blocks, and the patterns
#: that draw them, each built on the foundations.
BLOCKS, PATTERNS = "lab-blocks", "lab-patterns"
LISTED = {"type": "array", "items": {"type": "object"}}
V = pl.Version.parse


def component_text(**fields: Any) -> str:
    return yaml_text(bound("component", status="experimental", **fields))


def block(**more: Any) -> str:
    """A block that shows its `head`, with what `more` declares beside."""
    head = {"text": {"content": "head", "style": "type.body", "fill": "text-primary"}}
    return component_text(
        about="A head.",
        fields={"type": "object", "required": ["head"], "properties": {"head": {"type": "string"}}},
        parts={"head": {**head, "width": "=:width"}},
        preferred={"height": "=head.bottom"},
        **more,
    )


def write_blocks(root: Path, version: str, *, twice: bool = False) -> None:
    """A version of the blocks: a card; a card that declares the option `size`; an arrow,
    which takes ends; and a frame, which draws its `cards` where `twice`, so that a list a
    pattern draws and passes on to it is drawn twice."""
    components = add_library(root, BLOCKS, version, builds_on={"foundations": 1}) / "components"
    write(components / "card.yaml", block())
    write(components / "sized.yaml", block(options={"size": ["small", "large"]}))
    arrow = {"l": {"line": {"stroke": "line"}, "connect": "straight"}}
    write(components / "arrow.yaml", component_text(about="An arrow.", ends=True, parts=arrow))
    cards = {"repeat": "cards", "draw": f"{BLOCKS}/card", "width": "=:width", "column": {}}
    box = {"box": {"fill": "surface"}, "width": "=:width", "height": "=:height"}
    frame = component_text(
        about="A frame of cards.",
        fields={"type": "object", "properties": {"cards": LISTED}},
        parts={"cards": cards} if twice else {"box": box},
        preferred={"height": "=@space.4"},
    )
    write(components / "frame.yaml", frame)


def write_patterns(root: Path, version: str, *, size: bool = False, frame: bool = False) -> None:
    """A version of the patterns: a row of items, which declares the arrangement field
    `size` for them where `size`; and cards tied to each other, which also pass their cards
    on to the blocks' frame where `frame`."""
    builds_on = {"foundations": 1, BLOCKS: 1}
    components = add_library(root, PATTERNS, version, builds_on=builds_on) / "components"
    items = {"repeat": "items", "draw": f"{BLOCKS}/card", "width": "=:width", "row": {}}
    arranged = {"items": {"arrangement": {"size": {"words": ["one", "two"]}}}}
    write(
        components / "row.yaml",
        component_text(
            about="A row of items.",
            fields={"type": "object", "properties": {"items": LISTED}},
            parts={"items": items},
            preferred={"height": "=items.height"},
            **({"lists": arranged} if size else {}),
        ),
    )
    cards = {"repeat": "cards", "draw": f"{BLOCKS}/card", "width": "=@space.4 * 4", "column": {}}
    parts: dict[str, Any] = {
        "cards": cards,
        "links": {"repeat": "links", "draw": f"{BLOCKS}/arrow"},
    }
    if frame:
        parts["frame"] = {
            "use": f"{BLOCKS}/frame",
            "fields": {"cards": "cards"},
            "x": "=@space.4 * 5",
            "width": "=@space.4 * 4",
        }
    write(
        components / "net.yaml",
        component_text(
            about="Cards tied to each other.",
            fields={"type": "object", "properties": {"cards": LISTED, "links": LISTED}},
            lists={"links": {"ends": ["from", "to"]}},
            parts=parts,
            preferred={"height": "=@space.4 * 6"},
        ),
    )


#: A row whose first item names the sized card and gives `size`.
ROW = {
    "use": f"{PATTERNS}/row",
    "items": [
        {"id": "a", "use": f"{BLOCKS}/sized", "head": "A", "size": "large"},
        {"id": "b", "head": "B"},
    ],
}

#: Two cards and a tie between them.
NET = {
    "use": f"{PATTERNS}/net",
    "cards": [{"id": "a", "head": "A"}, {"id": "b", "head": "B"}],
    "links": [{"id": "ab", "from": {"item": "cards[a]"}, "to": {"item": "cards[b]"}}],
}


def lab_project(
    tmp_path: Path,
    body: Mapping[str, Any],
    lock: Mapping[str, str] | None,
    blocks: Mapping[str, bool],
    patterns: Mapping[str, Mapping[str, bool]],
    **fields: Any,
) -> Path:
    """The draft `flow` of `body` under `lock`, in a project that holds the foundations, the
    test brand, and each version of the blocks (`write_blocks`, whether its frame draws its
    cards) and of the patterns (`write_patterns`, with its options) given, all listed."""
    root = drawing_project(tmp_path, lock=lock, picture=False, **fields)
    for version, twice in blocks.items():
        write_blocks(root, version, twice=twice)
    for version, given in patterns.items():
        write_patterns(root, version, **given)
    unreleased = {"released": False}
    listed = {
        name: {"source": {"kind": "project"}, "versions": {v: unreleased for v in versions}}
        for name, versions in ((BLOCKS, blocks), (PATTERNS, patterns))
    }
    write_list(
        root,
        {
            "foundations": {"source": {"kind": "shipped"}, "versions": {"1.0.0": unreleased}},
            "test-brand": {"source": {"kind": "project"}, "versions": {"1.0.0": unreleased}},
            "tests": {"source": {"kind": "project"}, "versions": {"1.0.0": unreleased}},
            **listed,
        },
    )
    write_content(root, body=dict(body))
    return root


def lab_lock(blocks: str | None, patterns: str) -> dict[str, str]:
    """The lock of the lab piece: the foundations, the test brand, and the versions given."""
    lock = {"foundations": "1.0.0", "test-brand": "1.0.0", PATTERNS: patterns}
    return lock if blocks is None else {**lock, BLOCKS: blocks}


def judged(
    root: Path, blocks: str, patterns: str, fit: Any = None, foundations: str = "1.0.0"
) -> list[Any]:
    """What the fit of the piece finds in the combination of the test brand and the
    versions given, the foundations at 1.0.0 unless `foundations` says otherwise."""
    held = pl.Held(root, "visual")
    fit = fit or pl.fit(piece_of(root), held)
    versions = {**lab_lock(blocks, patterns), "foundations": foundations}
    return fit({name: held.library(name, V(text)) for name, text in versions.items()})


def test_versions_under_which_an_item_carries_a_key_both_declare_do_not_fit(
    tmp_path: Path,
) -> None:
    root = lab_project(
        tmp_path,
        ROW,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False},
        {"1.0.0": {}, "1.1.0": {"size": True}},
    )

    [misfit] = judged(root, "1.0.0", "1.1.0")

    assert misfit.rule == "clash"
    assert misfit.said == (
        f"the item `body.items[a]` carries `size`, which both its component `{BLOCKS}/sized` "
        f"and its list declare"
    )
    assert misfit.implicates == {"foundations", BLOCKS, PATTERNS}
    assert judged(root, "1.0.0", "1.0.0") == []


@pytest.mark.parametrize(
    "lock",
    [
        pytest.param(lab_lock("1.0.0", "1.1.0"), id="the-lock-shows-it"),
        pytest.param(lab_lock(None, "1.1.0"), id="a-library-named-for-the-first-time"),
    ],
)
def test_a_clash_the_lock_shows_or_cannot_show_holds_nothing_back(
    tmp_path: Path, lock: dict[str, str]
) -> None:
    root = lab_project(
        tmp_path,
        ROW,
        lock,
        {"1.0.0": False},
        {"1.1.0": {"size": True}, "1.2.0": {"size": True}},
    )
    assert judged(root, "1.0.0", "1.2.0") == []


def test_versions_under_which_a_component_draws_an_ends_list_twice_do_not_fit(
    tmp_path: Path,
) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {"frame": True}},
    )

    found = judged(root, "1.1.0", "1.0.0")

    assert [(misfit.rule, misfit.said) for misfit in found] == [
        ("end", "the end `from` of the tie `body.links[ab]` would not be found"),
        ("end", "the end `to` of the tie `body.links[ab]` would not be found"),
    ]
    assert found[0].implicates == {"foundations", BLOCKS, PATTERNS}
    assert judged(root, "1.0.0", "1.0.0") == []


def test_an_end_the_lock_does_not_find_holds_nothing_back(tmp_path: Path) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": True, "1.1.0": True},
        {"1.0.0": {"frame": True}},
    )
    assert judged(root, "1.1.0", "1.0.0") == []


def test_a_loss_only_both_newest_versions_show_is_found_in_that_combination_alone(
    tmp_path: Path,
) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {}, "1.1.0": {"frame": True}},
    )
    fit = pl.fit(piece_of(root), pl.Held(root, "visual"))
    lost = {
        (blocks, patterns): [misfit.rule for misfit in judged(root, blocks, patterns, fit)]
        for blocks in ("1.0.0", "1.1.0")
        for patterns in ("1.0.0", "1.1.0")
    }
    assert lost == {
        ("1.0.0", "1.0.0"): [],
        ("1.0.0", "1.1.0"): [],
        ("1.1.0", "1.0.0"): [],
        ("1.1.0", "1.1.0"): ["end", "end"],
    }


def test_each_file_a_version_holds_is_read_once_across_the_combinations_judged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {}, "1.1.0": {"frame": True}},
    )
    read: list[Path | None] = []
    reader = pl.read_component

    def counted(path: Path | None) -> Any:
        read.append(path)
        return reader(path)

    monkeypatch.setattr(pl, "read_component", counted)
    fit = pl.fit(piece_of(root), pl.Held(root, "visual"))
    for blocks in ("1.0.0", "1.1.0"):
        for patterns in ("1.0.0", "1.1.0"):
            judged(root, blocks, patterns, fit)

    assert len(read) == len(set(read)) > 0
    assert root / f"visual/libraries/{BLOCKS}/parts/1.1.0/components/frame.yaml" in read


def test_a_piece_with_no_lock_yet_has_no_fit_to_judge(tmp_path: Path) -> None:
    root = lab_project(tmp_path, ROW, None, {"1.0.0": False}, {"1.0.0": {}})
    assert pl.fit(piece_of(root), pl.Held(root, "visual")) is None


def frame_on_a_phone(root: Path, version: str) -> None:
    """The blocks' frame at `version` draws its cards on a phone alone: the net's cards are
    drawn twice there, by the net and by its frame."""
    path = root / f"visual/libraries/{BLOCKS}/parts/{version}/components/frame.yaml"
    frame = reading.read_yaml(path)
    frame["parts"]["cards"]["when"] = ON_PHONE
    write(path, yaml_text(frame))


def test_versions_that_lose_an_end_at_one_size_do_not_fit_and_name_the_size(
    tmp_path: Path,
) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {"frame": True}},
        modes={"device": ["desktop", "phone"]},
    )
    add_device(root)
    frame_on_a_phone(root, "1.1.0")

    found = judged(root, "1.1.0", "1.0.0")

    assert [(misfit.rule, misfit.said) for misfit in found] == [
        ("end", f"the end `from` of the tie `body.links[ab]` would not be found at `{PHONE}`"),
        ("end", f"the end `to` of the tie `body.links[ab]` would not be found at `{PHONE}`"),
    ]
    assert judged(root, "1.0.0", "1.0.0") == []


def test_versions_that_lose_an_end_at_every_size_say_it_as_a_piece_of_one_size_does(
    tmp_path: Path,
) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {"frame": True}},
        modes={"device": ["desktop", "phone"]},
    )
    add_device(root)

    found = judged(root, "1.1.0", "1.0.0")

    assert [misfit.said for misfit in found] == [
        "the end `from` of the tie `body.links[ab]` would not be found",
        "the end `to` of the tie `body.links[ab]` would not be found",
    ]


def test_the_lock_search_reads_the_foundations_declarations_once_for_each_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {}, "1.1.0": {"frame": True}},
        modes={"device": ["desktop", "phone"]},
    )
    add_device(root)
    read: list[Path] = []
    reader = pl.tokens.read_declarations

    def counted(path: Path, **given: Any) -> Any:
        read.append(path)
        return reader(path, **given)

    monkeypatch.setattr(pl.tokens, "read_declarations", counted)
    fit = pl.fit(piece_of(root), pl.Held(root, "visual"))
    for blocks in ("1.0.0", "1.1.0"):
        for patterns in ("1.0.0", "1.1.0"):
            judged(root, blocks, patterns, fit)

    assert read == [root / "visual/libraries/standard/foundations/1.0.0/roles.yaml"]


#: The axis `device` as the newer foundations the projector tests hold declare it: the two
#: modes `DEVICE` gives, and the projector beside.
PROJECTOR = "device: {kind: size, modes: [desktop, phone, projector], default: desktop}"


def add_newer_foundations(root: Path) -> None:
    """The foundations 1.1.0 beside the 1.0.0 the project holds: a copy of it, listed
    unreleased."""
    folder = root / "visual/libraries/standard/foundations"
    shutil.copytree(
        folder / "1.0.0", folder / "1.1.0", ignore=shutil.ignore_patterns("__pycache__")
    )
    path = folder / "1.1.0" / "library.yaml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("version: 1.0.0", "version: 1.1.0", 1), encoding="utf-8")
    listed = reading.read_yaml(root / "visual/libraries/libraries.yaml")["libraries"]
    listed["foundations"]["versions"]["1.1.0"] = {"released": False}
    write_list(root, listed)


def add_projector(root: Path) -> None:
    """The foundations 1.1.0 beside the 1.0.0 the project holds, once `add_device` gave it
    the axis `device`: a copy of it whose axis adds the mode `projector`, listed unreleased.
    The test brand gives the projector the desktop's tokens."""
    add_newer_foundations(root)
    path = root / "visual/libraries/standard/foundations/1.1.0/roles.yaml"
    path.write_text(
        path.read_text(encoding="utf-8").replace(DEVICE, PROJECTOR, 1), encoding="utf-8"
    )
    resolver = root / "visual/libraries/test-brand/brand/1.0.0/test-brand.resolver.json"
    data = json.loads(resolver.read_text(encoding="utf-8"))
    data["modifiers"]["device"]["contexts"]["projector"] = []
    resolver.write_text(json.dumps(data, indent=2), encoding="utf-8")


def net_on_devices(tmp_path: Path, devices: list[str], foundations: str) -> Path:
    """The net under a lock of the foundations at `foundations`, drawn on `devices`, in a
    project that holds the foundations 1.0.0, which declares no size axis, and the blocks
    1.0.0 and 1.1.0, whose frame at 1.1.0 draws the net's cards."""
    lock = {**lab_lock("1.0.0", "1.0.0"), "foundations": foundations}
    blocks = {"1.0.0": False, "1.1.0": True}
    return lab_project(
        tmp_path, NET, lock, blocks, {"1.0.0": {"frame": True}}, modes={"device": devices}
    )


def projector_project(tmp_path: Path, devices: list[str], foundations: str = "1.0.0") -> Path:
    """The net under a lock of the foundations at `foundations`, drawn on `devices`, in a
    project that holds the foundations 1.0.0 and 1.1.0, only the latter declaring the mode
    `projector`, and the blocks 1.0.0 and 1.1.0, whose frame at 1.1.0 draws the net's cards
    on a phone alone."""
    root = net_on_devices(tmp_path, devices, foundations)
    add_device(root)
    add_projector(root)
    frame_on_a_phone(root, "1.1.0")
    return root


def device_project(
    tmp_path: Path, devices: list[str], foundations: str = "1.0.0", on_a_phone: bool = True
) -> Path:
    """The net under a lock of the foundations at `foundations`, drawn on `devices`, in a
    project that holds the foundations 1.0.0 and 1.1.0, only the latter declaring the axis
    `device`, and the blocks 1.0.0 and 1.1.0, whose frame at 1.1.0 draws the net's cards on
    a phone alone where `on_a_phone`, and on every device otherwise."""
    root = net_on_devices(tmp_path, devices, foundations)
    add_newer_foundations(root)
    add_device(root, foundations="1.1.0")
    if on_a_phone:
        frame_on_a_phone(root, "1.1.0")
    return root


def test_a_mode_only_the_newer_foundations_hold_loses_nothing_under_the_older(
    tmp_path: Path,
) -> None:
    """Under the lock, the piece is placed at each key it names that the lock's foundations
    hold, and at no other: only there is what the newer versions place compared."""
    alone = projector_project(tmp_path / "alone", ["projector"])
    beside = projector_project(tmp_path / "beside", ["phone", "projector"])

    assert judged(alone, "1.1.0", "1.0.0", foundations="1.1.0") == []
    assert judged(beside, "1.0.0", "1.0.0", foundations="1.1.0") == []
    assert [(misfit.rule, misfit.said) for misfit in judged(beside, "1.1.0", "1.0.0")] == [
        ("end", "the end `from` of the tie `body.links[ab]` would not be found"),
        ("end", "the end `to` of the tie `body.links[ab]` would not be found"),
    ]


def test_foundations_that_lack_a_mode_the_lock_places_the_piece_in_lose_its_ends_there(
    tmp_path: Path,
) -> None:
    root = projector_project(tmp_path, ["projector"], foundations="1.1.0")

    found = judged(root, "1.0.0", "1.0.0")

    assert [(misfit.rule, misfit.said) for misfit in found] == [
        ("end", "the end `from` of the tie `body.links[ab]` would not be found"),
        ("end", "the end `to` of the tie `body.links[ab]` would not be found"),
    ]
    assert all(misfit.implicates == {"foundations"} for misfit in found)


#: What the fit finds under the blocks 1.1.0 where they lose the net's ends at each key
#: compared.
ENDS_LOST = [
    ("end", "the end `from` of the tie `body.links[ab]` would not be found"),
    ("end", "the end `to` of the tie `body.links[ab]` would not be found"),
]


@pytest.mark.parametrize("devices", [["phone"], ["desktop", "phone"]])
def test_an_axis_only_the_newer_foundations_hold_loses_nothing_under_the_older(
    tmp_path: Path, devices: list[str]
) -> None:
    """Under the lock, whose foundations declare no `device`, the piece is placed at
    `default`, which the newer foundations spell as the desktop (DEC-004 point 3). So the
    blocks 1.1.0, which lose the net's ends on a phone, lose nothing at a key the lock
    places the piece at."""
    root = device_project(tmp_path, devices)

    assert judged(root, "1.0.0", "1.0.0", foundations="1.1.0") == []
    assert judged(root, "1.1.0", "1.0.0", foundations="1.1.0") == []


def test_a_loss_on_an_axis_both_foundations_hold_is_still_found(tmp_path: Path) -> None:
    """The foundations 1.0.0 and 1.1.0 both declare `device`, so the piece the lock places
    on a phone is compared there under the newer foundations, and the blocks 1.1.0 lose
    the net's ends there."""
    root = projector_project(tmp_path, ["phone"])

    assert judged(root, "1.0.0", "1.0.0", foundations="1.1.0") == []
    found = judged(root, "1.1.0", "1.0.0", foundations="1.1.0")
    assert [(misfit.rule, misfit.said) for misfit in found] == ENDS_LOST


def test_under_foundations_that_lack_an_axis_a_loss_at_its_default_is_still_found(
    tmp_path: Path,
) -> None:
    """The key the lock places the piece at stays the same once the newer foundations add
    `device`, as its default: there the piece is compared."""
    root = device_project(tmp_path, ["desktop", "phone"], on_a_phone=False)

    found = judged(root, "1.1.0", "1.0.0", foundations="1.1.0")

    assert [(misfit.rule, misfit.said) for misfit in found] == ENDS_LOST


def test_foundations_that_lack_an_axis_the_lock_places_the_piece_on_lose_its_ends_there(
    tmp_path: Path,
) -> None:
    root = device_project(tmp_path, ["phone"], foundations="1.1.0")

    found = judged(root, "1.0.0", "1.0.0")

    assert [(misfit.rule, misfit.said) for misfit in found] == ENDS_LOST
    assert all("foundations" in misfit.implicates for misfit in found)


# --- a side of a before-and-after (DEC-003 point 8, DEC-013 point 5) ----------------------------

#: The text a step's card draws, as the `tests` library ships it, and in another style.
HEAD = "text: {content: head, style: type.body, fill: text-primary}"
CHANGED_HEAD = "text: {content: head, style: type.heading, fill: text-primary}"


def every_file(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def previews_of(root: Path) -> dict[str, str]:
    """The previews of the piece as its own location draws them."""
    drawn_project = project_of(root)
    found: dict[str, str] = {}
    for language, (key,), drawn in pl.drawn(drawn_project, stand_in_scenes(drawn_project), "svg"):
        found.update(pl.preview_files(PIECE, language, key, drawn.pages))
    return found


#: What a person may set each field an export's fingerprint leaves out to, unlike what
#: `lay_out_drawing` writes. A field added to that list and not here fails the test below.
LEFT_OUT_VALUES = {
    "accept-losses": [{"plugin": "svg", "what": "accent", "reason": "Seen."}],
    "audience": "Someone else.",
    "copy-place": "docs/images",
    "explains": True,
    "media": ["screen", "room"],
    "pinned": True,
    "shown": "On a page.",
    "state": "published",
}


@pytest.mark.parametrize("field", fingerprint.PIECE_FIELDS_LEFT_OUT)
def test_a_field_an_export_leaves_out_changes_no_scene(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    """The list holds to what scenes read (DEC-016 point 1). This piece shows no fact of an
    export, so its state, which only such a fact may show, changes nothing either."""
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path)
    write_picture(root, framing)

    def scenes() -> list[tuple[str, dict[str, Any]]]:
        return [
            (language, made.scene.to_dict()) for language, made in stand_in_scenes(project_of(root))
        ]

    before, drawn = scenes(), previews_of(root)
    path = root / PIECE_FOLDER / "piece.yaml"
    data = reading.read_yaml(path)
    assert data.get(field) != LEFT_OUT_VALUES[field]
    path.write_text(yaml_text({**data, field: LEFT_OUT_VALUES[field]}), encoding="utf-8")
    assert scenes() == before
    assert previews_of(root) == drawn


def changed_tests(folder: Path, version: str = "1.0.0") -> Path:
    """The `tests` library copied to `folder` at `version`, its card's head in another style."""
    shutil.copytree(TESTS, folder)
    card = folder / "components" / "card.yaml"
    card.write_text(card.read_text(encoding="utf-8").replace(HEAD, CHANGED_HEAD), encoding="utf-8")
    library = folder / "library.yaml"
    library.write_text(
        library.read_text(encoding="utf-8").replace("version: 1.0.0", f"version: {version}"),
        encoding="utf-8",
    )
    return folder


def shipped_tests(folder: Path) -> Any:
    """What a capability ships under the `tests` library's number, from `folder`."""
    files = tuple(every_file(folder))
    number = copies.Version.parse("1.0.0")
    place = copies.places.Place(("tests",), "parts")
    return copies.Source("tests", number, folder, files, {"released": False}, None, place)


def test_a_side_with_no_version_given_is_what_the_pieces_own_location_draws(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path, picture=False)
    side = before_after.drawing(root, "visual", PIECE, LOCK, facts=stand_ins_of(root))
    assert side.why == ""
    assert side.files == previews_of(root)
    assert sorted(side.files) == [f"{PIECE}.en.colour-scheme.dark.svg", f"{PIECE}.en.default.svg"]


def test_a_version_given_stands_in_for_the_copy_and_no_file_of_the_project_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path, picture=False)
    source = shipped_tests(changed_tests(tmp_path / "shipped"))
    before = every_file(root)
    side = before_after.drawing(root, "visual", PIECE, LOCK, [source], facts=stand_ins_of(root))
    other = before_after.drawing(root, "visual", PIECE, LOCK, facts=stand_ins_of(root))
    assert side.why == ""
    assert sorted(before_after.differing(other, side)) == sorted(other.files)
    assert every_file(root) == before
    assert list((root / before_after.FOLDER).iterdir()) == []


def test_a_side_under_another_lock_draws_the_versions_it_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path, picture=False)
    changed_tests(root / "visual/libraries/tests/parts/1.1.0", "1.1.0")
    side = before_after.drawing(
        root, "visual", PIECE, {**LOCK, "tests": "1.1.0"}, facts=stand_ins_of(root)
    )
    other = before_after.drawing(root, "visual", PIECE, LOCK, facts=stand_ins_of(root))
    assert (side.why, other.why) == ("", "")
    assert sorted(before_after.differing(other, side)) == sorted(other.files)


def test_a_side_holds_the_pieces_own_files_and_the_locations_fonts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    brand = root / "visual/libraries/test-brand/brand/1.0.0"
    regular = brand / "fonts" / "SourceSansPro-Regular.otf"
    digest = f"sha256:{hashlib.sha256(regular.read_bytes()).hexdigest()}"
    base = brand / "tokens" / "base.tokens.json"
    data = json.loads(base.read_text(encoding="utf-8"))
    font = data["font"]["body"]["$extensions"]["pkit.visual-communication"]
    font["files"] = {"Source Sans Pro": {"hash": digest}}
    base.write_text(json.dumps(data, indent=2), encoding="utf-8")
    (root / "visual" / "fonts").mkdir()
    regular.rename(root / "visual" / "fonts" / "any-name.otf")
    side = before_after.drawing(root, "visual", PIECE, LOCK, facts=stand_ins_of(root))
    assert side.why == ""
    assert side.files == previews_of(root)
    assert all("data:image/png" in text for text in side.files.values())


def test_a_side_that_cannot_be_drawn_says_why_and_names_the_projects_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path, picture=False)
    write(root / PIECE_FOLDER / "content.en.yaml", "not: [content\n")
    side = before_after.drawing(root, "visual", PIECE, LOCK, facts=stand_ins_of(root))
    assert side.files == {}
    assert side.why.startswith(f"{PIECE_FOLDER}/content.en.yaml: ")
    assert list((root / before_after.FOLDER).iterdir()) == []


def test_a_side_whose_scenes_hold_no_page_says_why_once_for_every_language(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(
        tmp_path, top="foundations/nothing", picture=False, languages=["en", "cs"]
    )
    write_content(root, "cs")
    side = before_after.drawing(root, "visual", PIECE, LOCK, facts=stand_ins_of(root))
    assert side.files == {}
    assert side.why == (
        "the piece draws no page in `en`, `cs`: the piece's top names no component "
        "`foundations/nothing`"
    )
    assert list((root / before_after.FOLDER).iterdir()) == []


def test_a_top_that_cannot_be_read_names_the_component_and_no_path_of_the_side(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path, picture=False)
    write(
        root / "visual/libraries/standard/foundations/1.0.0/components/figure.yaml", "not: [yaml\n"
    )
    side = before_after.drawing(root, "visual", PIECE, LOCK, facts=stand_ins_of(root))
    assert side.files == {}
    assert side.why.startswith(
        "the piece draws no page in `en`: the component `foundations/figure` cannot be read: "
    )
    assert ".location." not in side.why


def test_a_language_with_no_page_and_nothing_found_is_a_side_that_cannot_be_drawn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path, top="foundations/deck", picture=False, languages=["en", "cs"])
    write_content(root, slides=[{"id": "first", "layout": "slide", "title": "The flow"}])
    write_content(root, "cs", slides=[])
    side = before_after.drawing(root, "visual", PIECE, LOCK, facts=stand_ins_of(root))
    assert side.files == {}
    assert side.why == "the piece draws no page in `cs`"


@pytest.mark.parametrize(
    ("library", "version"), [("../../..", "1.0.0"), ("tests", "../../../.."), ("tests", "2.0")]
)
def test_a_lock_entry_that_spells_no_version_reads_nothing_outside_the_library_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, library: str, version: str
) -> None:
    importable(monkeypatch, svg)
    root = drawing_project(tmp_path, picture=False)
    side = before_after.drawing(
        root, "visual", PIECE, {**LOCK, library: version}, facts=stand_ins_of(root)
    )
    assert side.why.startswith(f"the lock of {PIECE_FOLDER}/piece.yaml names `{library}: ")


# --- the facts of an export ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("shows", "part", "text"),
    [
        ("files", "language", "en"),
        ("files", "state", "published"),
        ("number", "number", "v88"),
        ("date", "date", "2088-08-28"),
    ],
)
def test_each_scene_takes_the_pieces_language_and_state_and_the_stand_ins(
    tmp_path: Path, shows: str, part: str, text: str
) -> None:
    root = stamped(tmp_path, shows, state="published")
    piece = piece_of(root)
    [(_, result)] = pl.Project(piece, piece.lock, pl.Held(root, "visual")).scenes(
        facts=piece.stand_ins
    )
    element = result.scene.find(f"figure/body/{part}")
    assert element is not None
    assert element.properties["text"] == text


def test_what_fills_the_facts_is_a_required_argument_of_computing_the_scenes() -> None:
    """No caller takes a filling by default (DEC-016 point 5)."""
    facts = inspect.signature(pl.Project.scenes).parameters["facts"]
    assert facts.kind is inspect.Parameter.KEYWORD_ONLY
    assert facts.default is inspect.Parameter.empty


@pytest.mark.parametrize(
    ("shows", "part", "text"), [("number", "number", "v7"), ("date", "date", "2026-01-02")]
)
def test_a_scene_shows_what_its_caller_fills(
    tmp_path: Path, shows: str, part: str, text: str
) -> None:
    project = project_of(stamped(tmp_path, shows))
    [(_, result)] = project.scenes(facts=layout.Facts("v7", "2026-01-02", "draft"))
    element = result.scene.find(f"figure/body/{part}")
    assert element is not None
    assert element.properties["text"] == text


@pytest.mark.parametrize(("exported", "number"), [(None, "v1"), (41, "v42")])
def test_a_preview_fills_this_clones_next_number_and_the_date_of_the_run(
    tmp_path: Path, exported: int | None, number: str
) -> None:
    root = stamped(tmp_path, "number", state="published")
    if exported is not None:
        exported_up_to(root, exported)
    now = datetime(2026, 11, 7, 23, 30, tzinfo=UTC)
    filling = exports.preview_filling(piece_of(root), now)
    assert filling == exports.Filling(layout.Facts(number, "2026-11-07", "published"))
    assert filling.why == ""


def test_a_preview_fills_the_date_of_this_run_by_default(tmp_path: Path) -> None:
    before = today()
    filling = exports.preview_filling(piece_of(stamped(tmp_path, "date")))
    assert filling.facts.date in {before, today()}


#: A record of exports that conflicts on a merge, as version control leaves it.
CONFLICTED = (
    "<<<<<<< HEAD\n"
    "pkit_schema: visual-communication:exports\nschema_version: 1\nversions: []\n"
    "=======\n"
    "pkit_schema: visual-communication:exports\nschema_version: 1\nversions: []\n"
    ">>>>>>> other\n"
)


def test_a_preview_that_cannot_read_the_next_number_takes_the_stand_ins_and_says_why(
    tmp_path: Path,
) -> None:
    root = stamped(tmp_path, "number")
    write(root / PIECE_FOLDER / "exports.yaml", CONFLICTED)
    piece = piece_of(root)
    filling = exports.preview_filling(piece)
    assert filling.facts == piece.stand_ins
    assert filling.why.startswith(f"no next number can be read ({PIECE_FOLDER}/exports.yaml: ")
    assert str(root) not in filling.why


@pytest.mark.parametrize("by", ["state", "record"])
def test_a_final_pieces_preview_takes_the_stand_ins_and_says_why(tmp_path: Path, by: str) -> None:
    root = stamped(tmp_path, "number", state="final" if by == "state" else "draft")
    if by == "record":
        write(
            root / PIECE_FOLDER / "exports.yaml",
            "pkit_schema: visual-communication:exports\nschema_version: 1\nversions: []\n"
            "handed-out: 1\n",
        )
    piece = piece_of(root)
    assert exports.preview_filling(piece) == exports.Filling(
        piece.stand_ins, exports.NO_NEXT_EXPORT
    )


def test_what_a_run_says_of_a_stand_in_names_each_element_and_why(tmp_path: Path) -> None:
    project = project_of(stamped(tmp_path, "number"))
    shown = exports.shown_stand_ins(project.scenes(facts=project.piece.stand_ins))
    took = exports.Filling(project.piece.stand_ins, "why")
    assert took.said(shown) == "why, so a stand-in shows: `version` at `figure/body/number`"
    assert exports.Filling(project.piece.stand_ins).said(shown) == ""
    files = project_of(stamped(tmp_path / "files", "files"))
    assert exports.shown_stand_ins(files.scenes(facts=files.piece.stand_ins)) == []
    assert took.said([]) == ""


@pytest.mark.parametrize("shows", ["files", "number"])
def test_an_exports_findings_take_the_stand_ins_and_only_a_shown_number_is_filled_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shows: str
) -> None:
    """The scenes the findings rest on take the stand-ins, whatever the clone holds. Only a
    piece that shows a version's number or its date is computed again, with the number and
    the date the export fills (DEC-016 point 5)."""
    importable(monkeypatch, svg)
    root = stamped(tmp_path, shows)
    exported_up_to(root, 41)
    taken = filled(monkeypatch, pl)
    project = project_of(root)
    planned = exports.plan(project)
    assert planned.facts == layout.Facts("v42", planned.facts.date, "draft")
    again = [] if shows == "files" else [planned.facts]
    assert taken == [project.piece.stand_ins, *again]


def test_the_search_for_a_lock_places_a_piece_that_shows_a_fact(tmp_path: Path) -> None:
    root = stamped(tmp_path, "number")
    piece = piece_of(root)
    held = pl.Held(root, "visual")
    versions = {
        name: held.library(name, pl.Version.parse(version)) for name, version in piece.lock.items()
    }
    assert pl.fit(piece, held)(versions) == []


# --- a format that holds modes (DEC-023 points 1 to 3) -----------------------------------------

(html, html_declaration, shared_files) = load(
    "visual-communication", "plugins.html", "plugins.html_declaration", "shared_files"
)

#: The pairs the HTML renderer declares for its format, read as data.
PAIRS = html_declaration.DECLARATION["holds-modes"]["html"]

#: The foundations' two value axes, and the size axis the size tests add.
AXES = {
    "colour-scheme": pl.tokens.Axis("colour-scheme", "value", ("light", "dark"), "light"),
    "contrast": pl.tokens.Axis("contrast", "value", ("standard", "high"), "standard"),
    "device": pl.tokens.Axis("device", "size", ("desktop", "phone"), "desktop"),
}

DARK_KEY = "colour-scheme.dark"
HIGH_KEY = "contrast.high"


def every_combination(**named: list[str]) -> list[dict[str, str]]:
    return pl.keys.combinations(named, AXES)


def test_every_mode_the_foundations_ship_shares_one_file_at_one_size() -> None:
    combinations = every_combination(
        **{"colour-scheme": ["light", "dark"], "contrast": ["standard", "high"]}
    )
    assert shared_files.files_of(combinations, AXES, PAIRS) == [
        ("default", DARK_KEY, HIGH_KEY, f"{DARK_KEY}+{HIGH_KEY}")
    ]


def test_each_key_over_size_axes_a_format_tells_none_of_apart_takes_a_file_of_its_own() -> None:
    combinations = every_combination(
        **{"colour-scheme": ["light", "dark"], "device": ["desktop", "phone"]}
    )
    assert shared_files.files_of(combinations, AXES, PAIRS) == [
        ("default", DARK_KEY),
        (PHONE, f"{DARK_KEY}+{PHONE}"),
    ]


def test_a_mode_with_no_pair_takes_a_file_of_its_own_drawn_from_the_scene_of_its_size() -> None:
    """Every mode the foundations ship has a pair, so a pair left out stands for one."""
    pairs = {**PAIRS, "colour-scheme": {**PAIRS["colour-scheme"], "pairs": {"light": "light"}}}
    combinations = every_combination(
        **{
            "colour-scheme": ["light", "dark"],
            "contrast": ["standard", "high"],
            "device": ["desktop", "phone"],
        }
    )
    assert shared_files.files_of(combinations, AXES, pairs) == [
        ("default", HIGH_KEY),
        (DARK_KEY, f"{DARK_KEY}+{HIGH_KEY}"),
        (PHONE, f"{HIGH_KEY}+{PHONE}"),
        (f"{DARK_KEY}+{PHONE}", f"{DARK_KEY}+{HIGH_KEY}+{PHONE}"),
    ]


def test_a_pair_on_a_size_axis_shares_no_file() -> None:
    pairs = {
        **PAIRS,
        "device": {"signal": "pointer", "pairs": {"desktop": "fine", "phone": "coarse"}},
    }
    combinations = every_combination(device=["desktop", "phone"])
    assert shared_files.files_of(combinations, AXES, pairs) == [("default",), (PHONE,)]


def test_with_no_pair_every_combination_takes_a_file_of_its_own() -> None:
    combinations = every_combination(**{"colour-scheme": ["light", "dark"]})
    assert shared_files.files_of(combinations, AXES, {}) == [("default",), (DARK_KEY,)]


class Spy:
    """A renderer of the format `spy`, which holds the modes the pairs it is given name, or of
    one key at a time where it is given none: each call it is handed, and an empty file."""

    def __init__(self, pairs: Mapping[str, Any] | None) -> None:
        self.calls: list[dict[str, Any]] = []
        self.declaration: dict[str, Any] = {
            "name": "spy",
            "kind": "renderer",
            "version": "1.0.0",
            "seam": seam.SEAM_VERSION,
            "module": "spy",
            "draws": {},
        }
        if pairs is not None:
            self.declaration["holds-modes"] = {"spy": pairs}

    def render(
        self,
        scene: Mapping[str, Any] | None = None,
        *,
        scenes: Mapping[str, Mapping[str, Any]] | None = None,
        **handed: Any,
    ) -> Any:
        held = {"default": scene} if scene is not None else dict(scenes or {})
        sizes = {key: each["size-key"] for key, each in held.items()}
        self.calls.append({"size-keys": sizes, **handed})
        return html.Drawn(b"", [], [])


@pytest.fixture
def spied() -> Any:
    made: list[Spy] = []

    def spy(pairs: Mapping[str, Any] | None) -> Spy:
        held = Spy(pairs)
        seam.register(held.declaration, held)
        made.append(held)
        return held

    yield spy
    seam.unregister("spy")


def test_a_file_of_several_keys_is_handed_over_in_one_call_with_each_keys_colours_and_pictures(
    tmp_path: Path, spied: Any
) -> None:
    root = drawing_project(
        tmp_path, modes={"colour-scheme": ["light", "dark"], "contrast": ["standard", "high"]}
    )
    write_picture(root, framing)
    project = project_of(root)
    spy = spied(PAIRS)

    drawn = list(pl.drawn(project, stand_in_scenes(project), "spy"))

    held = ("default", DARK_KEY, HIGH_KEY, f"{DARK_KEY}+{HIGH_KEY}")
    assert [(language, keys) for language, keys, _ in drawn] == [("en", held)]
    [call] = spy.calls
    assert call["form"] == "spy"
    assert call["keys"] == dict(zip(project.keys, project.combinations, strict=True))
    assert list(call["keys"]) == list(held)
    document = project.values()
    assert call["colours"] == {key: pl.colours_at(document, key) for key in held}
    [(_, result)] = stand_in_scenes(project)
    scene = result.scene.to_dict()
    assert call["pictures"] == {key: project.env.handed(scene, key) for key in held}
    assert call["pictures"]["default"]
    assert call["font_file"] == project.brand.font_file


def test_a_renderer_of_one_key_at_a_time_is_handed_each_key_alone(
    tmp_path: Path, spied: Any
) -> None:
    root = drawing_project(tmp_path, picture=False)
    project = project_of(root)
    spy = spied(None)

    drawn = list(pl.drawn(project, stand_in_scenes(project), "spy"))

    assert [keys for _, keys, _ in drawn] == [("default",), (DARK_KEY,)]
    assert [sorted(call) for call in spy.calls] == [
        ["colours", "font_file", "key", "pictures", "shadows", "size-keys"]
    ] * 2
    assert [call["key"] for call in spy.calls] == ["default", DARK_KEY]


def test_what_hands_the_keys_groups_them_by_the_pairs_the_declaration_names_alone(
    tmp_path: Path, spied: Any
) -> None:
    root = drawing_project(
        tmp_path,
        picture=False,
        modes={"colour-scheme": ["light", "dark"], "contrast": ["standard", "high"]},
    )
    project = project_of(root)
    spy = spied({"contrast": PAIRS["contrast"]})

    drawn = list(pl.drawn(project, stand_in_scenes(project), "spy"))

    assert [keys for _, keys, _ in drawn] == [
        ("default", HIGH_KEY),
        (DARK_KEY, f"{DARK_KEY}+{HIGH_KEY}"),
    ]
    assert [tuple(call["keys"]) for call in spy.calls] == [keys for _, keys, _ in drawn]


def test_a_file_holds_every_key_its_group_gives_it_whichever_keys_are_asked(
    tmp_path: Path, spied: Any
) -> None:
    root = drawing_project(tmp_path, picture=False)
    project = project_of(root)
    spy = spied(PAIRS)

    drawn = list(pl.drawn(project, stand_in_scenes(project), "spy", [DARK_KEY]))

    assert [keys for _, keys, _ in drawn] == [("default", DARK_KEY)]
    assert list(spy.calls[0]["keys"]) == ["default", DARK_KEY]


def test_the_html_renderer_takes_every_mode_of_both_devices_in_one_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    importable(monkeypatch, html)
    root = on_devices(
        tmp_path, modes={"colour-scheme": ["light", "dark"], "device": ["desktop", "phone"]}
    )
    project = project_of(root)

    drawn = list(pl.drawn(project, stand_in_scenes(project), "html"))

    [(_, keys, made)] = drawn
    assert keys == ("default", DARK_KEY, PHONE, f"{DARK_KEY}+{PHONE}")
    text = made.document.decode()
    assert re.findall(r"width:min\(100%,([0-9.]+)px\)", text) == ["960", "480"]
    assert re.findall(r'data-key="([^"]+)"', text) == ["default"]


#: What the test brand gives a phone beside a narrower figure: a ground of its own colour, in
#: every scheme, since the device's tokens resolve last.
PHONE_GROUND = {
    **NARROW,
    "background": {"$type": "color", "$value": "{palette.black}"},
}


def page_values(file: bytes) -> list[tuple[str, dict[str, str]]]:
    """Each rule of a page file's root: the signals it lies under, and what it declares."""
    text = file.decode()
    return [
        (media, dict(part.split(":", 1) for part in held.split(";") if part))
        for media, held in re.findall(r"(?:@media ([^{]*)\{)?:root\{([^}]*)\}", text)
    ]


def test_each_mode_of_a_size_takes_its_values_at_that_size(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A colour a size changes takes that size's value in every mode, in the one file
    that holds both sizes (DEC-023 point 3, DEC-021 point 8)."""
    importable(monkeypatch, html)
    root = drawing_project(
        tmp_path,
        picture=False,
        modes={"colour-scheme": ["light", "dark"], "device": ["desktop", "phone"]},
    )
    add_device(root, PHONE_GROUND)
    project = project_of(root)
    document = project.values()

    [(_, _, made)] = pl.drawn(project, stand_in_scenes(project), "html")
    rules = page_values(made.document)

    black = "#000000"
    assert hex_of(pl.colours_at(document, PHONE)["background"]) == black
    assert hex_of(pl.colours_at(document, f"{DARK_KEY}+{PHONE}")["background"]) == black
    desktop = {hex_of(pl.colours_at(document, key)["background"]) for key in ("default", DARK_KEY)}
    assert black not in desktop
    desktop_rules, phone_rules = rules[:2], rules[2:]
    assert [media for media, _ in rules] == [
        "(width>=720px)",
        "(prefers-color-scheme:dark)",
        "(720px>width)",
        "(prefers-color-scheme:dark)",
    ]
    assert [held["--background"] for _, held in phone_rules] == [black, black]
    assert {held["--background"] for _, held in desktop_rules} == desktop


def test_a_piece_of_one_mode_takes_a_file_of_that_key_under_no_signals_rule(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An axis the piece names no mode of stays at its default."""
    importable(monkeypatch, html)
    root = drawing_project(tmp_path, picture=False, modes={"colour-scheme": ["dark"]})
    project = project_of(root)

    [(_, keys, made)] = list(pl.drawn(project, stand_in_scenes(project), "html"))

    assert keys == (DARK_KEY,)
    [(media, held)] = page_values(made.document)
    assert media == ""
    assert held["color-scheme"] == "dark"
    dark = pl.colours_at(project.values(), DARK_KEY)
    assert held["--background"] == hex_of(dark["background"])
    assert "prefers-contrast" not in made.document.decode()
