"""`pkit visual render <piece>` (visual-communication DEC-002 point 5, DEC-003 point 9,
DEC-005 points 13 and 14, DEC-087): the lock moved and written, the findings record, the
previews, a PDF preview when asked, and what it prints. Run in this process, the SVG and PDF
renderers standing in for the import a run makes when it draws, and the test producer
registered."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests import visual_communication_producer as producer
from tests.in_process import load, run_main
from tests.test_visual_communication_pdf import read as read_pdf
from tests.test_visual_communication_pipeline import (
    BLOCKS,
    CONFLICTED,
    EXPORTS_FOLDER,
    LONG,
    NET,
    PATTERNS,
    PHONE,
    PHONE_WIDE,
    PIECE,
    PIECE_FOLDER,
    ROW,
    TESTS,
    device_project,
    drawing_project,
    exported_up_to,
    filled,
    lab_lock,
    lab_project,
    list_drawing_libraries,
    on_devices,
    projector_project,
    stamped,
    today,
    write_content,
    write_picture,
)
from tests.visual_communication_project import (
    CONFIG,
    RECORDED_DEFAULT,
    importable,
    write,
    write_list,
)
from tests.visual_communication_writes import FULL, failing

script, svg, pdf, seam, framing, files, reading, pl, checks, libraries = load(
    "visual-communication",
    "render.py",
    "plugins.svg",
    "plugins.pdf",
    "plugins.seam",
    "framing",
    "files",
    "reading",
    "pipeline",
    "checks",
    "libraries",
)

PREVIEWS = ".pkit/capabilities/visual-communication/project/local/previews/flow"
FINDINGS = f"{PIECE_FOLDER}/findings.yaml"
TESTS_FOLDER = "visual/libraries/tests/parts/1.0.0"
BRAND_FONT = "visual/libraries/test-brand/brand/1.0.0/fonts/SourceSansPro-Regular.otf"
LOCATION = RECORDED_DEFAULT


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """The renderers stand in for the import a run makes when it draws, and the test
    producer is registered, for the length of the test."""
    importable(monkeypatch, svg, pdf)
    producer.register(seam)
    yield
    seam.unregister(producer.NAME)
    seam.unregister("svg")
    seam.unregister("pdf")


def run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run_main(script, *args, cwd=root)


def findings_of(root: Path) -> str:
    return (root / FINDINGS).read_text(encoding="utf-8")


def previews(root: Path) -> dict[str, str]:
    folder = root / PREVIEWS
    return {path.name: path.read_text(encoding="utf-8") for path in sorted(folder.glob("*.svg"))}


def height(svg_text: str) -> float:
    found = re.match(r'<svg [^>]*height="([0-9.]+)"', svg_text)
    assert found is not None
    return float(found.group(1))


def experimental(*traces: tuple[str, str]) -> list[str]:
    return [
        f"fact: {PIECE_FOLDER}/piece.yaml#{trace}: the piece uses `{use}`, which is "
        f"experimental: its library may still change it in any release"
        for trace, use in traces
    ]


EXPERIMENTAL = experimental(
    ("figure", "foundations/figure"),
    ("figure/body", "tests/steps"),
    ("figure/body/steps[note]", "tests/callout"),
    ("figure/body/steps[note]/pictures[square]", "tests/picture"),
    ("figure/body/steps[plan]", "tests/card"),
)

#: The statement on a piece that names no medium, which the render shows among its facts
#: (DEC-055 point 10).
NO_MEDIUM = (
    f"fact: {PIECE_FOLDER}/piece.yaml#media: the piece names no medium it is shown in under "
    "`media`, so no text's size was measured, in any language or at any size"
)


# --- the walking skeleton, end to end -----------------------------------------------------------


def test_it_draws_a_figure_of_steps_and_a_callout_over_a_produced_picture(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path, lock=None, head=LONG)
    piece_yaml = (root / PIECE_FOLDER / "piece.yaml").read_text(encoding="utf-8")
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    # Without a lock, the piece's picture cannot be produced: the first render writes it.
    assert shown.stdout.splitlines()[:2] == [
        LOCATION,
        "lock: `foundations@1.0.0` (at `standard/foundations`), "
        "`test-brand@1.0.0` (at `test-brand/brand`), `tests@1.0.0` (at `tests/parts`)",
    ]
    assert (root / PIECE_FOLDER / "piece.yaml").read_text(encoding="utf-8") == (
        piece_yaml + "lock:\n  foundations: 1.0.0\n  test-brand: 1.0.0\n  tests: 1.0.0\n"
    )

    write_picture(root, framing)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert shown.stdout.splitlines() == [
        f"previews: 2 file(s) in {PREVIEWS}/",
        *EXPERIMENTAL,
        NO_MEDIUM,
        f"findings: 6 kept in {FINDINGS}",
    ]
    drawn = previews(root)
    assert sorted(drawn) == ["flow.en.colour-scheme.dark.svg", "flow.en.default.svg"]
    light = drawn["flow.en.default.svg"]
    assert 'data-key="default"' in light and 'data-renderer="svg 1.5.0"' in light
    assert '<image data-id="figure/body/steps[note]/pictures[square]/image"' in light
    assert ">Here</tspan>" in light and ">The flow.</tspan>" in light
    assert '@font-face{font-family:"Source Sans Pro"' in light
    assert drawn["flow.en.colour-scheme.dark.svg"] != light

    record = reading.read_yaml(root / FINDINGS)
    assert files.shape_problems(record, "findings") == []
    assert {entry["code"] for entry in record["findings"]} == {
        "component-experimental",
        "text-size-unmeasured",
    }
    assert all(entry["file"] == "piece.yaml" for entry in record["findings"])


def test_the_figure_grows_with_its_steps_texts_and_nothing_overflows(tmp_path: Path) -> None:
    def drawn(case: str, head: str) -> tuple[float, Any]:
        root = drawing_project(tmp_path / case, head=head)
        write_picture(root, framing)
        assert run(root, PIECE).returncode == 0
        piece = pl.read_piece(root, "visual", PIECE)
        project = pl.Project(piece, piece.lock, pl.Held(root, "visual"))
        [(_, result)] = project.scenes(facts=piece.stand_ins)
        return height(previews(root)["flow.en.default.svg"]), result

    short, _ = drawn("short", "Plan.")
    tall, result = drawn("long", LONG + LONG)
    assert tall > short
    assert [f.code for f in result.findings] == []
    for element in _texts(result.scene.to_dict()):
        assert not element.get("overflow"), element["id"]
        assert element["measured-height"] <= element["height"], element["id"]


def test_a_piece_on_a_size_axis_has_a_preview_for_each_key_and_keeps_a_findings_size(
    tmp_path: Path,
) -> None:
    modes = {"colour-scheme": ["light", "dark"], "device": ["desktop", "phone"]}
    root = on_devices(tmp_path, head=PHONE_WIDE, modes=modes)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    drawn = previews(root)
    dark = "colour-scheme.dark"
    widths = {name: width(text) for name, text in drawn.items()}
    assert widths == {
        "flow.en.default.svg": 960.0,
        f"flow.en.{dark}.svg": 960.0,
        f"flow.en.{PHONE}.svg": 480.0,
        f"flow.en.{dark}+{PHONE}.svg": 480.0,
    }
    head = "figure/body/steps[plan]/head"
    [said] = [line for line in shown.stdout.splitlines() if line.startswith("fails: ")]
    assert said.startswith(f"fails: {PIECE_FOLDER}/content.en.yaml#{head}: `{PHONE}`: {head}: ")
    [kept] = [f for f in reading.read_yaml(root / FINDINGS)["findings"] if f["level"] == "fails"]
    assert (kept["code"], kept["message"]) == ("text-overflow", said.split(f"#{head}: ", 1)[1])


def width(svg_text: str) -> float:
    found = re.match(r'<svg [^>]*width="([0-9.]+)"', svg_text)
    assert found is not None
    return float(found.group(1))


def _texts(element: dict[str, Any]) -> Iterator[dict[str, Any]]:
    if element.get("type") == "text":
        yield element
    for child in element.get("children", []):
        yield from _texts(child)


# --- the lock -----------------------------------------------------------------------------------


def newer_tests(root: Path, *, released: bool = False) -> None:
    """The `tests` library at 1.1.0 too, every version listed as `released` says."""
    folder = root / "visual" / "libraries" / "tests/parts" / "1.1.0"
    shutil.copytree(TESTS, folder)
    library = folder / "library.yaml"
    library.write_text(
        library.read_text(encoding="utf-8").replace("version: 1.0.0", "version: 1.1.0"),
        encoding="utf-8",
    )
    list_drawing_libraries(root, released=released)


def test_a_drafts_lock_moves_to_the_newest_in_its_major_keeping_every_other_byte(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path)
    newer_tests(root)
    path = root / PIECE_FOLDER / "piece.yaml"
    path.write_text("# Kept.\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
    before = path.read_text(encoding="utf-8")
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert (
        "lock: `foundations@1.0.0` (at `standard/foundations`), "
        "`test-brand@1.0.0` (at `test-brand/brand`), `tests@1.1.0` (at `tests/parts`)"
    ) in shown.stdout
    assert path.read_text(encoding="utf-8") == before.replace("tests: 1.0.0", "tests: 1.1.0")
    assert files.shape_problems(reading.read_yaml(path), "piece") == []


def test_a_pinned_pieces_lock_stays(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, pinned=True)
    newer_tests(root)
    before = (root / PIECE_FOLDER / "piece.yaml").read_text(encoding="utf-8")
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert "lock:" not in shown.stdout
    assert (root / PIECE_FOLDER / "piece.yaml").read_text(encoding="utf-8") == before


@pytest.mark.parametrize(
    "fields",
    [
        pytest.param({"state": "final"}, id="final"),
        pytest.param({"state": "final", "pinned": True}, id="final-pinned"),
        pytest.param({"state": "published"}, id="published"),
        pytest.param({"state": "published", "pinned": False}, id="published-not-pinned"),
    ],
)
def test_no_render_moves_a_final_or_a_published_lock_with_a_newer_version_held(
    tmp_path: Path, fields: dict[str, Any]
) -> None:
    root = drawing_project(tmp_path, **fields)
    newer_tests(root)
    before = (root / PIECE_FOLDER / "piece.yaml").read_bytes()
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert "lock:" not in shown.stdout
    assert (root / PIECE_FOLDER / "piece.yaml").read_bytes() == before


@pytest.mark.parametrize("state", ["final", "published"])
def test_a_final_or_a_published_lock_that_cannot_be_drawn_refuses_and_says_the_state(
    tmp_path: Path, state: str
) -> None:
    lock = {"foundations": "1.0.0", "test-brand": "2.0.0", "tests": "1.0.0"}
    root = drawing_project(tmp_path, state=state, lock=lock)
    before = (root / PIECE_FOLDER / "piece.yaml").read_bytes()
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert shown.stdout == ""
    assert shown.stderr == (
        f"error: visual/pieces/flow/piece.yaml: the piece is {state}, so no render moves its "
        "lock: the lock names `test-brand@2.0.0`, which the project does not hold: "
        f"restore it\n"
    )
    assert (root / PIECE_FOLDER / "piece.yaml").read_bytes() == before
    assert not (root / CONFIG).exists()
    assert not (root / FINDINGS).exists()


@pytest.mark.parametrize(
    ("state", "fix"),
    [
        pytest.param(
            "final",
            "write back the lock of the version handed out, which is no move of it",
            id="final",
        ),
        pytest.param("published", "set it back to a draft for its first render", id="published"),
    ],
)
def test_a_final_or_a_published_piece_with_no_lock_is_refused_and_told_of_no_pin(
    tmp_path: Path, state: str, fix: str
) -> None:
    root = drawing_project(tmp_path, state=state, lock=None)
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert shown.stderr == (
        f"error: visual/pieces/flow/piece.yaml: the piece is {state}, so no render moves its "
        f"lock: {fix}\n"
    )
    assert not (root / FINDINGS).exists()


# --- findings, losses and refusals --------------------------------------------------------------


def test_a_missing_picture_is_a_finding_naming_produce_and_never_a_refusal(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert (
        f"fails: {PIECE_FOLDER}/content.en.yaml#figure/body/steps[note]/pictures[square]/image: "
        f"figure/body/steps[note]/pictures[square]/image: the piece has no produced output "
        f"`square`: {PIECE_FOLDER}/produced/square/record.yaml does not exist: the picture was "
        f"never produced — run `pkit visual produce flow square`"
    ) in shown.stdout.splitlines()
    assert len(previews(root)) == 2


def test_it_prints_each_loss_the_piece_does_not_accept(tmp_path: Path) -> None:
    """A renderer that declares no `rx` and no `stroke-width` of a box: what the cards lose
    is printed and kept, unless the piece accepts it."""
    declaration = dict(seam.declaration("svg", seam.RENDERER))
    draws = dict(declaration["draws"])
    draws["box"] = {k: v for k, v in draws["box"].items() if k != "stroke-width"}
    seam.register({**declaration, "draws": draws}, svg)
    accepting = [{"plugin": "svg", "what": "figure/body/steps[plan]/box", "reason": "Thin."}]
    root = drawing_project(tmp_path, **{"accept-losses": accepting})
    write_picture(root, framing)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    printed = [line for line in shown.stdout.splitlines() if line.startswith("loss: ")]
    assert printed == [
        "loss: the svg renderer leaves out `figure/body/steps[build]/box`: the svg renderer "
        "draws no `stroke-width` of a box",
    ]
    record = reading.read_yaml(root / FINDINGS)
    assert [entry["where"] for entry in record["findings"] if entry["code"] == "loss"] == [
        "figure/body/steps[build]/box"
    ]


def test_the_previews_of_before_are_replaced(tmp_path: Path) -> None:
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    assert run(root, PIECE).returncode == 0
    path = root / PIECE_FOLDER / "piece.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("    - dark\n", ""), encoding="utf-8")
    assert run(root, PIECE).returncode == 0
    assert sorted(previews(root)) == ["flow.en.default.svg"]


@pytest.mark.parametrize(
    ("fields", "said"),
    [
        pytest.param(
            {"lock": {"foundations": "1.0.0", "test-brand": "2.0.0", "tests": "1.0.0"}},
            "visual/pieces/flow/piece.yaml: the lock names `test-brand@2.0.0`, which the "
            "project does not hold",
            id="brand-not-held",
        ),
        pytest.param(
            {"modes": {"colour-scheme": ["sepia"]}},
            "visual/pieces/flow/piece.yaml: `modes`:",
            id="no-such-mode",
        ),
    ],
)
def test_a_refusal_exits_1_and_writes_nothing(
    tmp_path: Path, fields: dict[str, Any], said: str
) -> None:
    pinned = {"pinned": True} if "lock" in fields else {}
    root = drawing_project(tmp_path, **fields, **pinned)
    before = (root / PIECE_FOLDER / "piece.yaml").read_text(encoding="utf-8")
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert shown.stdout == ""
    assert shown.stderr.startswith("error: ") and said in shown.stderr
    assert not (root / CONFIG).exists()
    assert not (root / FINDINGS).exists()
    assert not (root / PREVIEWS).exists()
    assert (root / PIECE_FOLDER / "piece.yaml").read_text(encoding="utf-8") == before


def _flow_mapping(root: Path) -> None:
    """`piece.yaml` written as one flow mapping, which cannot take a lock as text."""
    path = root / PIECE_FOLDER / "piece.yaml"
    path.write_text(json.dumps(reading.read_yaml(path)) + "\n", encoding="utf-8")


def _linked_record(root: Path) -> None:
    """The findings record a link to a file elsewhere, which a render never writes through."""
    elsewhere = root / "elsewhere.yaml"
    elsewhere.write_text("", encoding="utf-8")
    (root / FINDINGS).symlink_to(elsewhere)


@pytest.mark.parametrize(
    ("given", "said"),
    [
        pytest.param(_flow_mapping, "piece.yaml cannot take the lock as text", id="lock-text"),
        pytest.param(
            _linked_record,
            f"{FINDINGS} is reached through the link {FINDINGS}",
            id="record-linked",
        ),
    ],
)
def test_a_refusal_found_before_the_first_write_records_no_location(
    tmp_path: Path, given: Any, said: str
) -> None:
    root = drawing_project(tmp_path, lock=None)
    given(root)
    before = (root / PIECE_FOLDER / "piece.yaml").read_text(encoding="utf-8")
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert said in shown.stderr
    assert shown.stdout == ""
    assert not (root / CONFIG).exists()
    assert (root / PIECE_FOLDER / "piece.yaml").read_text(encoding="utf-8") == before
    assert not (root / PREVIEWS).exists()


def test_a_piece_the_location_lacks_is_refused(tmp_path: Path) -> None:
    root = drawing_project(tmp_path)
    shown = run(root, "other")
    assert shown.returncode == 1
    assert "the location holds no piece `other`" in shown.stderr


def test_a_component_whose_file_cannot_be_read_is_reported_at_that_file(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    (root / TESTS_FOLDER / "components" / "broken.yaml").write_text("parts: [\n", encoding="utf-8")
    write_content(root, body={"use": "tests/broken"})
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    said = (
        f"fails: {TESTS_FOLDER}/components/broken.yaml: the component `tests/broken` cannot be "
        f"read: does not parse as YAML: "
    )
    assert [line for line in shown.stdout.splitlines() if line.startswith(said)]
    assert "unknown-component" not in shown.stdout
    kept = reading.read_yaml(root / FINDINGS)["findings"]
    [entry] = [e for e in kept if e["code"] == "component-unreadable"]
    assert (entry["level"], entry["file"], entry["library"], entry["where"]) == (
        "fails",
        "components/broken.yaml",
        "tests@1.0.0",
        "",
    )
    assert "unknown-component" not in [e["code"] for e in kept]
    assert str(tmp_path) not in entry["message"]


def test_a_font_file_that_cannot_be_read_refuses_the_render_naming_it(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    (root / BRAND_FONT).write_bytes(b"not a font")
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert (
        f"the render of `{PIECE}` is refused before anything is laid out: "
        f"the font file {root / BRAND_FONT} cannot be read: "
    ) in shown.stderr
    assert not (root / PREVIEWS).exists()


# --- what a failed render leaves ----------------------------------------------------------------


def state(root: Path) -> dict[str, bytes | None]:
    """The files a render writes, with their bytes, or None where one is absent."""
    paths = [CONFIG, f"{PIECE_FOLDER}/piece.yaml", FINDINGS]
    found: dict[str, bytes | None] = {
        rel: (root / rel).read_bytes() if (root / rel).exists() else None for rel in paths
    }
    folder = root / PREVIEWS
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        found[path.relative_to(root).as_posix()] = path.read_bytes()
    return found


def rendered_once(tmp_path: Path) -> Path:
    """The piece rendered once, its location then unrecorded again, a newer `tests` held,
    so the next render moves its lock, and its first step's text changed, so the next
    render draws other previews."""
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    assert run(root, PIECE).returncode == 0
    (root / CONFIG).unlink()
    newer_tests(root)
    write_content(root, head="Plan the work again.")
    return root


def test_a_key_that_refuses_once_the_lock_is_chosen_leaves_every_file_as_it_was(
    tmp_path: Path,
) -> None:
    root = rendered_once(tmp_path)
    (root / PIECE_FOLDER / "notes.yaml").write_text(
        "pkit_schema: visual-communication:content\nschema_version: 2\n", encoding="utf-8"
    )
    before = state(root)
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert shown.stdout == ""
    assert shown.stderr.startswith("error: the findings record's key cannot be taken: ")
    assert "notes.yaml is at format 2" in shown.stderr
    assert state(root) == before


@pytest.mark.parametrize("file", ["flow.en.colour-scheme.dark.svg", "findings.yaml"])
def test_a_write_that_fails_leaves_the_previews_and_every_record_as_they_were(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, file: str
) -> None:
    root = rendered_once(tmp_path)
    before = state(root)
    with monkeypatch.context() as patch:
        failing(patch, write={file})
        shown = run(root, PIECE)
    assert shown.returncode == 1
    assert shown.stdout == ""
    folder = PIECE_FOLDER if file == "findings.yaml" else PREVIEWS
    assert shown.stderr == f"error: {folder}/{file} could not be written: {FULL}\n"
    assert state(root) == before
    assert run(root, PIECE).returncode == 0
    assert state(root) != before


def test_an_old_preview_is_removed_only_once_the_new_ones_are_written(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = rendered_once(tmp_path)
    path = root / PIECE_FOLDER / "piece.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("    - dark\n", ""), encoding="utf-8")
    before = state(root)
    failing(monkeypatch, write={"flow.en.default.svg"})
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert sorted(previews(root)) == ["flow.en.colour-scheme.dark.svg", "flow.en.default.svg"]
    assert state(root) == before


# --- a draft's lock held back from versions that do not fit (DEC-003 point 8, DEC-010 point 2,
# --- DEC-011 point 4) ---------------------------------------------------------------------------

#: Where the render states what it held back.
AT_LOCK = f"fact: {PIECE_FOLDER}/piece.yaml#lock:"


def locked(root: Path) -> dict[str, str]:
    return pl.read_piece(root, "visual", PIECE).lock


def kept_codes(root: Path) -> set[str]:
    return {entry["code"] for entry in reading.read_yaml(root / FINDINGS)["findings"]}


def test_a_draft_is_held_back_from_a_patterns_version_under_which_an_item_clashes(
    tmp_path: Path,
) -> None:
    root = lab_project(
        tmp_path,
        ROW,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False},
        {"1.0.0": {}, "1.1.0": {"size": True}},
    )

    shown = run(root, PIECE)

    assert shown.returncode == 0, shown.stderr
    said = (
        f"{AT_LOCK} the render held back `{PATTERNS}@1.1.0` (at `{PATTERNS}/parts`): under it, "
        "the item "
        f"`body.items[a]` carries `size`, which both its component `{BLOCKS}/sized` and its "
        "list declare"
    )
    assert said in shown.stdout.splitlines()
    assert locked(root) == lab_lock("1.0.0", "1.0.0")
    assert "held-clash" not in kept_codes(root)


@pytest.mark.parametrize(
    "lock",
    [
        pytest.param(lab_lock("1.0.0", "1.1.0"), id="under-its-lock"),
        pytest.param(None, id="under-a-first-lock"),
    ],
)
def test_a_clash_the_lock_shows_holds_nothing_back_and_its_finding_names_both_mends(
    tmp_path: Path, lock: dict[str, str] | None
) -> None:
    root = lab_project(
        tmp_path,
        ROW,
        lock,
        {"1.0.0": False},
        {"1.1.0": {"size": True}, "1.2.0": {"size": True}},
    )

    shown = run(root, PIECE)

    assert shown.returncode == 0, shown.stderr
    assert "held back" not in shown.stdout
    assert locked(root)[PATTERNS] == "1.2.0"
    [clash] = [f for f, _ in checks.check(root, only=PIECE).judged if f.code == "item-clash"]
    assert clash.fix == (
        "take the key off the item, or move the lock to versions under which the item's "
        "component and its list do not both declare it"
    )


def test_a_draft_is_held_back_from_a_blocks_version_that_draws_an_ends_list_twice(
    tmp_path: Path,
) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {"frame": True}},
    )

    shown = run(root, PIECE)

    assert shown.returncode == 0, shown.stderr
    said = (
        f"{AT_LOCK} the render held back `{BLOCKS}@1.1.0` (at `{BLOCKS}/parts`): under it, the "
        "end `from` of the "
        "tie `body.links[ab]` would not be found; the end `to` of the tie `body.links[ab]` "
        "would not be found"
    )
    assert said in shown.stdout.splitlines()
    assert locked(root) == lab_lock("1.0.0", "1.0.0")
    assert "drawn 2 times" not in shown.stdout
    assert "held-end" not in kept_codes(root)


def test_a_loss_only_both_newest_versions_show_holds_back_the_later_library_alone(
    tmp_path: Path,
) -> None:
    """The content names the patterns, which build on the blocks: the search reaches the
    blocks last, so it backs them off first."""
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {}, "1.1.0": {"frame": True}},
    )

    shown = run(root, PIECE)

    assert shown.returncode == 0, shown.stderr
    lines = shown.stdout.splitlines()
    assert lines[1:3] == [
        f"lock: `foundations@1.0.0` (at `standard/foundations`), "
        f"`{BLOCKS}@1.0.0` (at `{BLOCKS}/parts`), "
        f"`{PATTERNS}@1.1.0` (at `{PATTERNS}/parts`), `test-brand@1.0.0` (at `test-brand/brand`)",
        f"{AT_LOCK} the render held back `{BLOCKS}@1.1.0` (at `{BLOCKS}/parts`): under it, the "
        "end `from` of the "
        "tie `body.links[ab]` would not be found; the end `to` of the tie `body.links[ab]` "
        "would not be found",
    ]


@pytest.mark.parametrize(
    ("devices", "blocks"),
    [
        pytest.param(["projector"], "1.1.0", id="the-projector-alone"),
        pytest.param(["phone", "projector"], "1.0.0", id="a-phone-beside"),
    ],
)
def test_a_draft_drawn_in_a_mode_only_newer_foundations_hold_moves_its_lock_to_them(
    tmp_path: Path, devices: list[str], blocks: str
) -> None:
    """The blocks 1.1.0 lose the net's ends on a phone. So under a lock that places the
    piece on a phone they are held back, and under one that places it at no key they
    are not."""
    root = projector_project(tmp_path, devices)

    shown = run(root, PIECE)

    assert shown.returncode == 0, shown.stderr
    assert locked(root) == {**lab_lock(blocks, "1.0.0"), "foundations": "1.1.0"}
    held = [line for line in shown.stdout.splitlines() if "held back" in line]
    lost = (
        f"{AT_LOCK} the render held back `{BLOCKS}@1.1.0` (at `{BLOCKS}/parts`): under it, "
        f"{'; '.join(LOST)}"
    )
    assert held == ([] if blocks == "1.1.0" else [lost])


@pytest.mark.parametrize(
    ("devices", "on_a_phone", "blocks"),
    [
        pytest.param(["phone"], True, "1.1.0", id="a-phone"),
        pytest.param(["desktop", "phone"], False, "1.0.0", id="a-desktop-beside"),
    ],
)
def test_a_draft_drawn_on_an_axis_only_newer_foundations_hold_moves_its_lock_to_them(
    tmp_path: Path, devices: list[str], on_a_phone: bool, blocks: str
) -> None:
    """The lock's foundations declare no `device`, so the lock places the piece at
    `default`, the desktop's key under the newer foundations. The blocks 1.1.0 lose the
    net's ends on a phone alone, or on every device: they are held back only where they
    lose them at that key, for a piece drawn on the desktop."""
    root = device_project(tmp_path, devices, on_a_phone=on_a_phone)

    shown = run(root, PIECE)

    assert shown.returncode == 0, shown.stderr
    assert locked(root) == {**lab_lock(blocks, "1.0.0"), "foundations": "1.1.0"}
    held = [line for line in shown.stdout.splitlines() if "held back" in line]
    lost = (
        f"{AT_LOCK} the render held back `{BLOCKS}@1.1.0` (at `{BLOCKS}/parts`): under it, "
        f"{'; '.join(LOST)}"
    )
    assert held == ([] if blocks == "1.1.0" else [lost])


def test_past_its_bound_of_combinations_judged_the_render_keeps_the_lock_and_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = lab_project(
        tmp_path,
        NET,
        lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {"frame": True}},
    )
    monkeypatch.setattr(libraries, "SEARCH_JUDGED", 1)

    shown = run(root, PIECE)

    assert shown.returncode == 0, shown.stderr
    said = (
        f"{AT_LOCK} the search for versions that fit together stopped at its bound, 1 "
        "combinations judged, choosing among those of `foundations` (at `standard/foundations`), "
        f"`{BLOCKS}` (at `{BLOCKS}/parts`), `{PATTERNS}` (at `{PATTERNS}/parts`), "
        "`test-brand` (at `test-brand/brand`): the lock is kept, with the newest version that "
        "fits of each library it does not name yet; move the lock by hand, or take the versions "
        "no piece needs out of the library folder"
    )
    assert said in shown.stdout.splitlines()
    assert "held back" not in shown.stdout
    assert locked(root) == lab_lock("1.0.0", "1.0.0")


def proposed(root: Path, **given: Any) -> Any:
    """The move proposed for the piece, every version the list names marked released."""
    listed = reading.read_yaml(root / "visual" / "libraries" / "libraries.yaml")["libraries"]
    for library in listed.values():
        library["versions"] = {version: {"released": True} for version in library["versions"]}
    write_list(root, listed)
    piece = pl.read_piece(root, "visual", PIECE)
    held = libraries.Held(root, "visual")
    return libraries.propose_lock(
        held, pl.needed(piece), piece.lock, judge=pl.fit(piece, held), **given
    )


#: What a draft's render says under a version that clashes, and that loses an end.
CLASH = (
    f"the item `body.items[a]` carries `size`, which both its component `{BLOCKS}/sized` and "
    "its list declare"
)
LOST = [f"the end `{end}` of the tie `body.links[ab]` would not be found" for end in ("from", "to")]


def clashing(tmp_path: Path) -> Path:
    """A lab piece under a lock a newer version of the patterns would clash with."""
    lock = lab_lock("1.0.0", "1.0.0")
    return lab_project(
        tmp_path, ROW, lock, {"1.0.0": False}, {"1.0.0": {}, "1.1.0": {"size": True}}
    )


def losing(tmp_path: Path) -> Path:
    """A lab piece under a lock a newer version of the blocks would lose an end under."""
    lock = lab_lock("1.0.0", "1.0.0")
    blocks = {"1.0.0": False, "1.1.0": True}
    return lab_project(tmp_path, NET, lock, blocks, {"1.0.0": {"frame": True}})


def test_a_move_holds_back_a_clash_and_a_lost_end_in_the_words_a_render_uses(
    tmp_path: Path,
) -> None:
    clash = proposed(clashing(tmp_path / "clash"))
    lost = proposed(losing(tmp_path / "loss"))

    assert clash.lock == lost.lock == lab_lock("1.0.0", "1.0.0")
    [held_clash], [held_end] = clash.held_back, lost.held_back
    assert held_clash.label == f"{PATTERNS}@1.1.0"
    assert [(reason.rule, reason.said) for reason in held_clash.reasons] == [("clash", CLASH)]
    assert held_end.label == f"{BLOCKS}@1.1.0"
    assert [(reason.rule, reason.said) for reason in held_end.reasons] == [
        ("end", said) for said in LOST
    ]


def test_a_name_goes_past_a_clash_and_a_lost_end_and_the_check_still_finds_them(
    tmp_path: Path,
) -> None:
    clash = proposed(clashing(tmp_path / "clash"), names=[f"{PATTERNS}@1.1.0"])
    lost = proposed(losing(tmp_path / "loss"), names=[f"{BLOCKS}@1.1.0"])

    assert clash.lock == lab_lock("1.0.0", "1.1.0")
    assert lost.lock == lab_lock("1.1.0", "1.0.0")
    assert (clash.held_back, lost.held_back) == ((), ())
    assert [(misfit.rule, misfit.said) for misfit in clash.past] == [("clash", CLASH)]
    assert [(misfit.rule, misfit.said) for misfit in lost.past] == [("end", said) for said in LOST]


def test_a_pinned_lock_moved_by_hand_to_such_versions_shows_the_item_and_the_tie(
    tmp_path: Path,
) -> None:
    clashing = lab_project(
        tmp_path / "clash",
        ROW,
        lab_lock("1.0.0", "1.1.0"),
        {"1.0.0": False},
        {"1.0.0": {}, "1.1.0": {"size": True}},
        pinned=True,
    )
    losing = lab_project(
        tmp_path / "loss",
        NET,
        lab_lock("1.1.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {"frame": True}},
        pinned=True,
    )

    shown = run(clashing, PIECE)
    lost = run(losing, PIECE)

    assert (shown.returncode, lost.returncode) == (0, 0), shown.stderr + lost.stderr
    assert "held back" not in shown.stdout + lost.stdout
    report = checks.check(clashing, only=PIECE)
    assert [f.where for f, _ in report.judged if f.code == "item-clash"] == ["lock"]
    assert "the end `cards[a]` is drawn 2 times below `figure/body`" in lost.stdout


# --- the facts of an export ---------------------------------------------------------------------


@pytest.mark.parametrize("shows", ["number", "date", "narrow"])
def test_two_clones_with_different_exports_keep_the_same_findings(
    tmp_path: Path, shows: str
) -> None:
    """A render reads what no file holds from the stand-ins, so what either clone holds
    locally, and the day it runs, change nothing the record keeps (DEC-016 point 5). Their
    previews each show the clone's own next number."""
    roots = [drawing_project(tmp_path / clone, picture=False) for clone in ("one", "two")]
    for root in roots:
        write_content(root, body={"use": "tests/stamp", "shows": shows})
    exported_up_to(roots[1], 41)
    for root in roots:
        assert run(root, PIECE).returncode == 0
    assert findings_of(roots[0]) == findings_of(roots[1])
    assert ("text-overflow" in findings_of(roots[0])) == (shows == "narrow")
    shown = [previews(root)["flow.en.colour-scheme.dark.svg"] for root in roots]
    assert not any(STAND_INS[shows] in drawn for drawn in shown)
    if shows != "date":
        assert ">v1<" in shown[0] and ">v42<" in shown[1]


#: The text each fact a stamp shows takes as its stand-in.
STAND_INS = {"number": "v88", "narrow": "v88", "date": "2088-08-28"}


@pytest.mark.parametrize(("shows", "part"), [("number", "number"), ("date", "date")])
def test_a_preview_fills_this_clones_next_number_and_the_date_of_the_run(
    tmp_path: Path, shows: str, part: str
) -> None:
    root = stamped(tmp_path, shows=shows)
    exported_up_to(root, 41)
    before = today()
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    texts = {before, today()} if shows == "date" else {"v42"}
    drawn = previews(root)["flow.en.default.svg"]
    assert any(f">{text}<" in drawn for text in texts)
    assert "preview: " not in shown.stdout


def test_a_preview_on_a_record_of_exports_that_conflicts_takes_the_stand_ins_and_says_so(
    tmp_path: Path,
) -> None:
    root = stamped(tmp_path, shows="number")
    write(root / PIECE_FOLDER / "exports.yaml", CONFLICTED)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    said = [line for line in shown.stdout.splitlines() if line.startswith("preview: ")]
    assert len(said) == 1
    assert said[0].startswith(f"preview: no next number can be read ({PIECE_FOLDER}/exports.yaml: ")
    assert said[0].endswith("), so a stand-in shows: `version` at `figure/body/number`")
    assert ">v88<" in previews(root)["flow.en.default.svg"]


#: A component of the piece's own that shows a version's number in a width the stand-in
#: fits, and a number of ten digits does not.
NUMBER = """\
pkit_schema: visual-communication:component
schema_version: 1

status: experimental
about: A version's number, in a width for a number of a few digits.

parts:
  number:
    text: {fact: version, style: type.body, fill: text-primary}
    width: "=@space.3 * 3"

preferred:
  height: "=@space.4 * 2"
"""


def test_a_real_text_that_overflows_in_a_preview_is_said_and_no_record_keeps_it(
    tmp_path: Path,
) -> None:
    root = drawing_project(tmp_path, picture=False)
    write(root / PIECE_FOLDER / "components" / "number.yaml", NUMBER)
    write_content(root, body={"use": "piece/number"})
    exported_up_to(root, 1_000_000_000)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    said = [line for line in shown.stdout.splitlines() if line.startswith("preview: ")]
    assert said, shown.stdout
    assert all("text-overflow" not in line for line in said)
    assert said[0].startswith(f"preview: fails: {PIECE_FOLDER}/components/number.yaml")
    assert "figure/body/number: a word of fact:version in `piece/number` is wider" in said[0]
    assert "text-overflow" not in findings_of(root)
    assert "wider" not in "".join(
        line for line in shown.stdout.splitlines() if not line.startswith("preview: ")
    )


@pytest.mark.parametrize(
    ("shows", "state", "computed"),
    [
        ("number", "draft", 2),
        ("date", "published", 2),
        ("files", "draft", 1),
        ("number", "final", 1),
    ],
)
def test_a_piece_that_shows_a_number_or_a_date_is_computed_twice_and_any_other_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shows: str, state: str, computed: int
) -> None:
    """The findings come from scenes with the stand-ins, and only a preview that fills
    other text computes them again (DEC-016 point 5). A final piece's takes the stand-ins."""
    root = stamped(tmp_path, shows=shows, state=state)
    taken = filled(monkeypatch, pl)
    assert run(root, PIECE).returncode == 0
    stand_ins = pl.read_piece_file(root, "visual", PIECE).stand_ins
    assert len(taken) == computed
    assert taken[0] == stand_ins
    assert all(facts != stand_ins for facts in taken[1:])


# --- a final piece ------------------------------------------------------------------------------


def handed_out_field(root: Path) -> None:
    """A record of exports that names a version handed out."""
    write(
        root / PIECE_FOLDER / "exports.yaml",
        "pkit_schema: visual-communication:exports\nschema_version: 1\nversions: []\n"
        "handed-out: 1\n",
    )


@pytest.mark.parametrize("by", ["state", "field"])
def test_a_final_pieces_render_draws_its_previews_and_keeps_no_findings_record(
    tmp_path: Path, by: str
) -> None:
    root = drawing_project(tmp_path, state="final" if by == "state" else "draft")
    if by == "field":
        handed_out_field(root)
    newer_tests(root, released=True)
    before = (root / PIECE_FOLDER / "piece.yaml").read_bytes()
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert (root / PIECE_FOLDER / "piece.yaml").read_bytes() == before
    assert "lock:" not in shown.stdout
    assert not (root / FINDINGS).exists()
    assert sorted(path.name for path in (root / PREVIEWS).iterdir()) == [
        "flow.en.colour-scheme.dark.svg",
        "flow.en.default.svg",
    ]
    assert shown.stdout.splitlines()[-1].startswith("findings: ")
    assert " kept in no record: `flow` is final (its " in shown.stdout


def test_a_final_pieces_render_prints_what_it_finds(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, state="final", picture=False)
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert "its library may still change it in any release" in shown.stdout
    assert not (root / FINDINGS).exists()


def test_a_findings_record_left_from_before_stays(tmp_path: Path) -> None:
    root = drawing_project(tmp_path)
    assert run(root, PIECE).returncode == 0
    record = (root / FINDINGS).read_bytes()
    edit = root / PIECE_FOLDER / "piece.yaml"
    edit.write_text(edit.read_text(encoding="utf-8").replace("state: draft", "state: final"))
    assert run(root, PIECE).returncode == 0
    assert (root / FINDINGS).read_bytes() == record


@pytest.mark.parametrize(("shows", "word"), [("number", "version"), ("date", "date")])
def test_a_final_pieces_preview_takes_the_stand_ins_and_says_so(
    tmp_path: Path, shows: str, word: str
) -> None:
    root = stamped(tmp_path, shows=shows, state="final")
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    said = [line for line in shown.stdout.splitlines() if line.startswith("preview: ")]
    assert len(said) == 1
    assert said[0].startswith("preview: a final piece has no next export, so a stand-in shows: `")
    assert word in said[0]


def test_a_final_piece_that_shows_no_fact_says_nothing_of_a_stand_in(tmp_path: Path) -> None:
    root = stamped(tmp_path, shows="files", state="final")
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert "stand-in" not in shown.stdout


def test_a_failed_render_of_a_final_piece_leaves_its_previews_as_they_were(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = drawing_project(tmp_path, state="final")
    assert run(root, PIECE).returncode == 0
    before = {path.name: path.read_bytes() for path in (root / PREVIEWS).iterdir()}
    failing(monkeypatch, write=["flow.en.default.svg"])
    shown = run(root, PIECE)
    assert shown.returncode == 1
    assert FULL in shown.stderr
    assert {path.name: path.read_bytes() for path in (root / PREVIEWS).iterdir()} == before


# --- a PDF preview, drawn when asked (DEC-087) --------------------------------------------------

#: The PDF previews of the figure, one for each combination it names, in name order.
PDF_PREVIEWS = ["flow.preview.en.colour-scheme.dark.pdf", "flow.preview.en.default.pdf"]


def pdf_previews(root: Path) -> dict[str, bytes]:
    folder = root / PREVIEWS
    return {path.name: path.read_bytes() for path in sorted(folder.glob("*.pdf"))}


def said(shown: subprocess.CompletedProcess[str], start: str) -> list[str]:
    return [line for line in shown.stdout.splitlines() if line.startswith(start)]


def shown_text(data: bytes) -> list[list[str]]:
    """The text each page of a PDF shows, page by page."""
    file = read_pdf(data)
    return [file.lines(page) for page in file.pages()]


def test_a_render_asked_for_a_pdf_draws_one_for_each_combination_of_a_piece_exporting_none(
    tmp_path: Path,
) -> None:
    """The piece exports SVG alone: any piece may draw a PDF preview (DEC-087 points 1 to 3).
    Each holds the figure's page, beside the SVG previews, and its path is printed."""
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    assert pl.read_piece(root, "visual", PIECE).exports == ["svg"]
    shown = run(root, PIECE, "--pdf")
    assert shown.returncode == 0, shown.stderr
    drawn = pdf_previews(root)
    assert sorted(drawn) == PDF_PREVIEWS
    assert said(shown, "pdf preview: ") == [
        f"pdf preview: {PREVIEWS}/flow.preview.en.default.pdf",
        f"pdf preview: {PREVIEWS}/flow.preview.en.colour-scheme.dark.pdf",
    ]
    assert sorted(previews(root)) == ["flow.en.colour-scheme.dark.svg", "flow.en.default.svg"]
    for name, data in drawn.items():
        [page] = shown_text(data)
        assert "The flow." in page and "Plan the work." in "".join(page), name
    file = read_pdf(drawn["flow.preview.en.default.pdf"])
    info = int(re.findall(r"/Info (\d+) 0 R", file.trailer)[0])
    assert "/Preview (flow)" in file.value(info)
    assert drawn["flow.preview.en.default.pdf"] != drawn["flow.preview.en.colour-scheme.dark.pdf"]


def test_a_pdf_preview_takes_no_number_records_no_export_and_shows_the_next_ones(
    tmp_path: Path,
) -> None:
    """A preview fills the facts as this clone's next export would, and writes no record of
    exports, no exported file and no current copy (DEC-087 point 2)."""
    root = stamped(tmp_path, shows="number", state="published")
    exported_up_to(root, 41)
    exported = sorted(path.name for path in (root / EXPORTS_FOLDER).iterdir())
    shown = run(root, PIECE, "--pdf")
    assert shown.returncode == 0, shown.stderr
    drawn = pdf_previews(root)
    assert sorted(drawn) == PDF_PREVIEWS
    [page] = shown_text(drawn["flow.preview.en.default.pdf"])
    assert "v42" in page
    assert not (root / PIECE_FOLDER / "exports.yaml").exists()
    assert not (root / PIECE_FOLDER / "current-copy").exists()
    assert sorted(path.name for path in (root / EXPORTS_FOLDER).iterdir()) == exported


def test_a_render_not_asked_for_a_pdf_removes_every_file_from_before_and_names_each_pdf(
    tmp_path: Path,
) -> None:
    """Every render replaces the previews whole, so a PDF preview in the folder was drawn by
    the latest render (DEC-087 point 5)."""
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    assert run(root, PIECE, "--pdf").returncode == 0
    again = run(root, PIECE, "--pdf")
    assert again.returncode == 0, again.stderr
    assert said(again, "pdf preview removed: ") == []
    assert sorted(pdf_previews(root)) == PDF_PREVIEWS
    write(root / PREVIEWS / "flow.notes.txt", "left here")
    shown = run(root, PIECE)
    assert shown.returncode == 0, shown.stderr
    assert pdf_previews(root) == {}
    assert sorted(path.name for path in (root / PREVIEWS).iterdir()) == [
        "flow.en.colour-scheme.dark.svg",
        "flow.en.default.svg",
    ]
    assert said(shown, "pdf preview") == [
        f"pdf preview removed: {PREVIEWS}/{name}, which this render did not draw: render with "
        f"--pdf to draw it again"
        for name in PDF_PREVIEWS
    ]


def test_a_render_asked_for_a_pdf_removes_one_it_does_not_draw_again_without_the_hint(
    tmp_path: Path,
) -> None:
    """A render asked for a PDF still replaces the previews whole, so it removes a PDF preview
    it does not draw again and names it, but gives no hint to render with the flag it already
    has (DEC-087 point 5)."""
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    stale = "flow.preview.de.default.pdf"
    write(root / PREVIEWS / stale, "left by an older render")
    shown = run(root, PIECE, "--pdf")
    assert shown.returncode == 0, shown.stderr
    assert sorted(pdf_previews(root)) == PDF_PREVIEWS
    assert said(shown, "pdf preview removed: ") == [
        f"pdf preview removed: {PREVIEWS}/{stale}, which this render did not draw"
    ]


def pdf_without_stroke_width() -> None:
    """The PDF renderer, declaring no `stroke-width` of a box, for the length of the test."""
    declaration = dict(seam.declaration("pdf", seam.RENDERER))
    draws = dict(declaration["draws"])
    draws["box"] = {k: v for k, v in draws["box"].items() if k != "stroke-width"}
    seam.register({**declaration, "draws": draws}, pdf)


#: What the PDF renderer, declaring no `stroke-width` of a box, loses of each card.
PDF_LOSSES = [
    f"loss: the pdf renderer leaves out `figure/body/steps[{step}]/box`: the pdf renderer draws "
    f"no `stroke-width` of a box"
    for step in ("plan", "build")
]


@pytest.mark.parametrize(
    ("exports", "printed"),
    [
        pytest.param(["svg"], PDF_LOSSES, id="exports-no-pdf"),
        pytest.param(["svg", "pdf"], PDF_LOSSES[1:], id="exports-pdf"),
    ],
)
def test_a_pdf_previews_losses_are_printed_accepted_only_where_it_exports_pdf_and_never_kept(
    tmp_path: Path, exports: list[str], printed: list[str]
) -> None:
    """A loss is accepted only where its output is declared, and the flag adds nothing to what
    is kept: the findings record is the same with it or without it (DEC-087 point 4)."""
    pdf_without_stroke_width()
    accepting = [{"plugin": "pdf", "what": "figure/body/steps[plan]/box", "reason": "Thin."}]
    root = drawing_project(tmp_path, exports=exports, **{"accept-losses": accepting})
    write_picture(root, framing)
    plain = run(root, PIECE)
    assert plain.returncode == 0, plain.stderr
    assert said(plain, "loss: ") == []
    kept = findings_of(root)
    shown = run(root, PIECE, "--pdf")
    assert shown.returncode == 0, shown.stderr
    assert sorted(said(shown, "loss: ")) == sorted(printed)
    assert sorted(pdf_previews(root)) == PDF_PREVIEWS
    assert findings_of(root) == kept


def test_a_pdf_renderer_that_fails_refuses_the_render_and_leaves_every_file_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A renderer that stops without drawing a preview refuses the whole render, which names
    the failure and leaves the lock, the findings record and every preview as they were, a
    PDF preview from before among them (DEC-087 point 6)."""
    root = drawing_project(tmp_path)
    write_picture(root, framing)
    assert run(root, PIECE, "--pdf").returncode == 0
    (root / CONFIG).unlink()
    newer_tests(root)
    write_content(root, head="Plan the work again.")
    before = state(root)

    def failing_render(*given: Any, **named: Any) -> Any:
        raise ValueError("the font's table is damaged")

    monkeypatch.setattr(pdf, "render", failing_render)
    shown = run(root, PIECE, "--pdf")
    assert shown.returncode == 1
    assert shown.stdout == ""
    assert shown.stderr == (
        "error: the PDF renderer failed on `flow`, so the render writes nothing: ValueError: "
        "the font's table is damaged\n"
    )
    assert state(root) == before
    assert sorted(name for name in before if name.endswith(".pdf")) == [
        f"{PREVIEWS}/{name}" for name in PDF_PREVIEWS
    ]
