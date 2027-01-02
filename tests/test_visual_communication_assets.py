"""The asset folders a project names, and the 3D models in them (visual-communication DEC-101): what
a name finds, what `pkit visual check` says of a folder and of a model's file, and what the command
`save-model` writes where. The models are the fixture's, saved by that command, and glTF files the
tests put together by hand; no test starts a browser."""

from __future__ import annotations

import base64
import json
import struct
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.visual_communication_made_scenes import (
    MADE,
    MODEL,
    PIECE,
    made_project,
    scene_image,
    view,
)
from tests.visual_communication_project import CONFIG, OVERLAY, bound, importable, write, yaml_text

assets, models, saved_models, chromium, render, produce, check, save_model, grant, *plugins = load(
    "visual-communication",
    "assets",
    "models",
    "saved_models",
    "chromium",
    "render.py",
    "produce.py",
    "check.py",
    "save-model.py",
    "grant",
    "plugins.svg",
    "plugins.made_scene",
)

BEACON = MADE / "beacon.glb"
HELD = "visual/assets/beacon/beacon.glb"


@pytest.fixture(autouse=True)
def read_by_import(monkeypatch: pytest.MonkeyPatch) -> None:
    importable(monkeypatch, *plugins)


def configured(root: Path, **folders: str) -> None:
    """The project's configuration, which gives the location and the asset folders `folders`."""
    write(root / CONFIG, yaml_text(bound("config", location="visual", assets=folders)))


def findings(root: Path) -> list[tuple[str, str, str]]:
    """The label, the severity and the message of each finding of the check."""
    said = json.loads(run_main(check, "--json", cwd=root).stdout)["findings"]
    return [(each["label"], each["severity"], each["message"]) for each in said]


def labelled(root: Path, label: str) -> list[tuple[str, str]]:
    return [(severity, said) for each, severity, said in findings(root) if each == label]


# --- where a name leads -------------------------------------------------------------------------


def test_a_name_finds_a_file_in_the_folder_the_configuration_gives(tmp_path: Path) -> None:
    root = made_project(tmp_path)
    configured(root, product="src/assets", harbour="src/assets")
    write(root / "src/assets/ships/tug.glb", "x")

    for name in ("product", "harbour"):
        held = assets.find(root, "visual", f"{name}/ships/tug.glb")
        assert held == assets.Found(f"{name}/ships/tug.glb", "src/assets/ships/tug.glb")
    shared = assets.find(root, "visual", MODEL)
    assert shared == assets.Found(MODEL, HELD)


@pytest.mark.parametrize(
    ("name", "said"),
    [
        ("shared/../pieces/harbour/piece.yaml", "`..`"),
        ("shared//beacon.glb", "empty name"),
        ("/shared/beacon.glb", "starts with `/`"),
        ("shared\\beacon.glb/x", "holds '"),
        ("shared/*.glb", "'*'"),
        ("shared/a\tb.glb", "holds '\\t'"),
        ("shared/a\x85b.glb", "holds '\\x85'"),
        ("shared/a\ud800b.glb", "holds '\\ud800'"),
        ("ours/beacon.glb", "names no asset folder `ours`"),
        ("shared/beacon/Beacon.glb", "exact case: `visual/assets/beacon/beacon.glb`"),
        ("shared/beacon/gone.glb", "there is no `visual/assets/beacon/gone.glb`"),
    ],
)
def test_a_name_that_finds_nothing_says_why(tmp_path: Path, name: str, said: str) -> None:
    held = assets.find(made_project(tmp_path), "visual", name)
    assert isinstance(held, assets.Missing)
    assert said in held.why


@pytest.mark.parametrize("space", ["\u202f", "\u00a0", "\u3000"])
def test_a_name_may_hold_any_space_its_owner_wrote(tmp_path: Path, space: str) -> None:
    """macOS writes U+202F before the PM of a screenshot's name."""
    root = made_project(tmp_path)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    within = f"Screenshot 3.04.05{space}PM.glb"
    write(root / "visual/assets" / within, "x")
    held = assets.find(root, "visual", f"shared/{within}")
    assert held == assets.Found(f"shared/{within}", f"visual/assets/{within}")


def test_a_link_is_no_asset(tmp_path: Path) -> None:
    root = made_project(tmp_path)
    (root / "visual/assets/beacon/linked.glb").symlink_to(BEACON)
    held = assets.find(root, "visual", "shared/beacon/linked.glb")
    assert isinstance(held, assets.Missing) and "symbolic link" in held.why


def test_a_file_git_ignores_is_no_asset(tmp_path: Path) -> None:
    root = made_project(tmp_path)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    write(root / ".gitignore", "*.glb\n")
    held = assets.find(root, "visual", MODEL)
    assert isinstance(held, assets.Missing) and "git ignores it" in held.why


def test_a_folder_git_knows_by_another_case_is_no_ignored_one(tmp_path: Path) -> None:
    """Some file systems find `src/Assets` where git lists `src/assets`; others find nothing."""
    root = made_project(tmp_path)
    write(root / "src/assets/tug.png", "x")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "add", "src"], cwd=root, check=True)
    configured(root, product="src/Assets")
    held = assets.find(root, "visual", "product/tug.png")
    assert isinstance(held, assets.Missing)
    assert held.code == "asset-missing" and "ignores" not in held.why


@pytest.mark.parametrize(
    "folder",
    ["../elsewhere", "/etc", ".pkit/assets", ".hidden", "visual", ".", "visual/pieces/art"],
)
def test_a_folder_where_no_asset_may_lie_fails_and_is_not_read(tmp_path: Path, folder: str) -> None:
    root = made_project(tmp_path)
    configured(root, product=folder)

    [(severity, said)] = labelled(root, "asset-folder")

    assert severity == "error" and "`product`" in said
    assert "product" not in assets.folders(root, "visual")


def test_a_folder_inside_another_fails_and_one_folder_by_two_names_does_not(tmp_path: Path) -> None:
    root = made_project(tmp_path)
    configured(root, product="src/assets", harbour="src/assets")
    assert labelled(root, "asset-folder") == []

    configured(root, product="src/assets", harbour="src/assets/harbour")

    [(severity, said)] = labelled(root, "asset-folder")
    assert severity == "error"
    assert "`harbour`" in said and "inside `src/assets`, the folder named `product`" in said


def test_a_shared_folder_outside_the_designers_grant_asks_for_the_line_to_add(
    tmp_path: Path,
) -> None:
    root = made_project(tmp_path)
    configured(root, shared="src/assets")
    write(root / OVERLAY, f"{grant.CATEGORY}:\n  - visual/\n")

    said = [
        each
        for each in json.loads(run_main(check, "--json", cwd=root).stdout)["findings"]
        if each["label"] == "asset-folder-not-granted"
    ]

    assert [each["severity"] for each in said] == ["warning"]
    assert "add the line `- src/assets`" in json.dumps(said[0])
    write(root / OVERLAY, f"{grant.CATEGORY}:\n  - visual/\n  - src/assets\n")
    assert labelled(root, "asset-folder-not-granted") == []


# --- a model in a piece -------------------------------------------------------------------------


def test_a_model_whose_file_is_missing_fails_and_stops_the_drawing_with_its_fix(
    tmp_path: Path,
) -> None:
    root = made_project(tmp_path, model=False)
    assert run_main(render, PIECE, cwd=root).returncode == 0

    [(severity, said)] = labelled(root, "asset-missing")
    assert severity == "error" and f"`{MODEL}`" in said and f"there is no `{HELD}`" in said
    stopped = run_main(produce, PIECE, cwd=root)
    assert stopped.returncode == 1 and f"add `{HELD}`" in stopped.stderr


def test_a_final_piece_takes_no_finding_for_a_model_that_is_gone(tmp_path: Path) -> None:
    root = made_project(tmp_path, model=False, state="final")
    assert labelled(root, "asset-missing") == []


def test_a_model_whose_folder_is_not_named_fails(tmp_path: Path) -> None:
    component = view(scene_image(models=["product/beacon.glb"]))
    root = made_project(tmp_path, component)
    assert run_main(render, PIECE, cwd=root).returncode == 0
    [(severity, said)] = labelled(root, "asset-name")
    assert severity == "error" and "names no asset folder `product`" in said


def pointer(data: bytes) -> bytes:
    """What a large-file store keeps in the place of `data`."""
    return (
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{models.sha256(data)}\n"
        f"size {len(data)}\n"
    ).encode()


def test_a_model_in_a_large_file_store_is_compared_by_its_pointer() -> None:
    data = BEACON.read_bytes()
    assert models.hash_of(pointer(data)) == models.hash_of(data)
    assert models.hash_of(data + b" ") != models.hash_of(data)


def test_drawing_stops_where_only_the_pointer_is_there_and_the_check_does_not(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = made_project(tmp_path)
    (root / HELD).write_bytes(pointer(BEACON.read_bytes()))
    assert run_main(render, PIECE, cwd=root).returncode == 0
    monkeypatch.setattr(chromium, "find", lambda path=None: Path("/a/browser"))
    monkeypatch.setattr(saved_models.three_pins, "wanting", lambda root, held: [])

    stopped = run_main(produce, PIECE, cwd=root)

    assert stopped.returncode == 1 and "run `git lfs pull`" in stopped.stderr
    assert labelled(root, "model-unreadable") == []


# --- what a model's file may hold ---------------------------------------------------------------


def glb(description: dict[str, Any], binary: bytes = b"") -> bytes:
    """A binary glTF 2 file of `description` and `binary`."""
    text = json.dumps({"asset": {"version": "2.0"}, **description}).encode()
    text += b" " * (-len(text) % 4)
    chunks = struct.pack("<I4s", len(text), b"JSON") + text
    if binary:
        chunks += struct.pack("<I4s", len(binary), b"BIN\x00") + binary
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def shapes(count: int, nodes: int = 1) -> dict[str, Any]:
    """A model of one shape of `count` points, placed by `nodes` nodes."""
    return {
        "accessors": [{"count": count, "componentType": 5126, "type": "VEC3"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "nodes": [{"mesh": 0}] * nodes,
    }


def packed(count: int) -> dict[str, Any]:
    """A stretch of a model that meshopt packs, which unpacks to 16 bytes for each `count`."""
    held = {"count": count, "byteStride": 16}
    return {"bufferViews": [{"byteLength": 9, "extensions": {"EXT_meshopt_compression": held}}]}


@pytest.mark.parametrize(
    "description",
    [
        shapes(99),
        {"extensionsRequired": ["EXT_meshopt_compression", "KHR_mesh_quantization"], **packed(99)},
        {"extensionsRequired": ["KHR_materials_unlit"]},
    ],
    ids=["plain", "packed-by-meshopt", "a-material"],
)
def test_a_model_drawing_reads_takes_no_finding(description: dict[str, Any]) -> None:
    models.check(glb(description))


#: A file drawing cannot read, by the words that say why.
UNREAD: dict[str, tuple[bytes, str]] = {
    "no-gltf": (b"\x89PNG" + b"x" * 30, "no binary glTF"),
    "cut-short": (glb(shapes(99))[:-4], "no whole glTF 2"),
    "draco": (
        glb({"extensionsRequired": ["KHR_draco_mesh_compression"]}),
        "it needs `KHR_draco_mesh_compression`, which drawing does not read",
    ),
    "a-packed-texture": (
        glb({"extensionsRequired": ["KHR_texture_basisu"]}),
        "it needs `KHR_texture_basisu`",
    ),
    "an-outside-buffer": (
        glb({"buffers": [{"uri": "https://elsewhere.invalid/a.bin"}]}),
        "the outside address `https://elsewhere.invalid/a.bin`",
    ),
    "a-file-beside-it": (glb({"images": [{"uri": "../secret.png"}]}), "outside address"),
    "unpacks-to-too-much": (glb(packed(10**9)), "it would unpack to 16000 MB"),
    "a-count-below-nothing": (glb({**shapes(-5)}), "no whole glTF file"),
    "draws-too-much": (glb(shapes(3 * 10**5, nodes=300)), "it draws 30000000 triangles"),
    "no-description": (glb({"meshes": 7, "nodes": [{"mesh": 0}]}), "no whole glTF file"),
}


@pytest.mark.parametrize("name", UNREAD)
def test_a_file_drawing_cannot_read_says_why(name: str) -> None:
    data, said = UNREAD[name]
    with pytest.raises(models.Unreadable, match=r".") as raised:
        models.check(data)
    assert said in raised.value.why


def test_a_model_drawing_cannot_read_fails_in_the_check_with_its_fix(tmp_path: Path) -> None:
    root = made_project(tmp_path)
    (root / HELD).write_bytes(UNREAD["draco"][0])
    assert run_main(render, PIECE, cwd=root).returncode == 0

    [(severity, said)] = labelled(root, "model-unreadable")

    assert severity == "error" and "KHR_draco_mesh_compression" in said
    assert "save a copy without that compression" in run_main(produce, PIECE, cwd=root).stderr


# --- saving a model -----------------------------------------------------------------------------


#: What the page says the file of its model does not hold.
LOST = {"thing": "the material `sail`", "parts": ["`colorNode`", "`sheen`"]}


class Page:
    """A stand-in for the page the browser opens, which makes the fixture's model."""

    refused: tuple[str, ...] = ()

    def ask(self, code: str, **_: Any) -> Any:
        if "save.js" not in code:
            return True
        data = base64.b64encode(BEACON.read_bytes()).decode("ascii")
        return {"data": data, "lost": [LOST]}


@pytest.fixture
def maker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A source that makes a model, with a stand-in for the browser that runs it."""

    @contextmanager
    def serving(program: Path, folder: Path, served: Any) -> Iterator[tuple[Page, str]]:
        yield Page(), "Chrome/1.2.3"

    monkeypatch.setattr(saved_models.shut_browser, "serving", serving)
    monkeypatch.setattr(saved_models.three_pins, "wanting", lambda root, held: [])
    monkeypatch.setattr(chromium, "find", lambda path=None: Path("/a/browser"))
    return MADE / "beacon.js"


def saving(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run_main(save_model, *args, cwd=root)


def test_save_model_writes_in_the_shared_folder_and_names_what_the_file_cannot_hold(
    tmp_path: Path, maker: Path
) -> None:
    root = made_project(tmp_path)
    configured(root, shared="src/assets")

    shown = saving(root, str(maker), "shared/ship/ship.glb")

    assert shown.returncode == 0, shown.stderr
    assert (root / "src/assets/ship/ship.glb").read_bytes() == BEACON.read_bytes()
    said = "lost: the material `sail`: the file does not hold `colorNode`, `sheen`\n"
    assert said in shown.stdout


def test_save_model_writes_over_a_file_only_where_it_is_told_to(
    tmp_path: Path, maker: Path
) -> None:
    root = made_project(tmp_path)
    (root / HELD).write_bytes(b"ours")

    stopped = saving(root, str(maker), MODEL)
    assert stopped.returncode == 1 and "is there already" in stopped.stderr
    assert (root / HELD).read_bytes() == b"ours"

    assert saving(root, str(maker), MODEL, "--replace").returncode == 0
    assert (root / HELD).read_bytes() == BEACON.read_bytes()


@pytest.mark.parametrize(
    "name", ["product/ship.glb", "shared/../ship.glb", "shared/ship.gltf", "ship.glb"]
)
def test_save_model_writes_nowhere_else(tmp_path: Path, maker: Path, name: str) -> None:
    root = made_project(tmp_path)
    configured(root, product="src/assets")
    before = {path for path in root.rglob("*") if path.is_file()}

    assert saving(root, str(maker), name).returncode == 1

    assert {path for path in root.rglob("*") if path.is_file()} == before


def test_a_browser_the_configuration_names_wrongly_stops_save_model_saying_so(
    tmp_path: Path,
) -> None:
    root = made_project(tmp_path)
    write(root / CONFIG, yaml_text(bound("config", location="visual", browser=7)))
    stopped = saving(root, str(MADE / "beacon.js"), "shared/ship.glb")
    assert stopped.returncode == 1 and stopped.stderr.startswith("error: ")
