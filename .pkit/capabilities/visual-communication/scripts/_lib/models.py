"""A 3D model's file, a glTF file as one `.glb`: its hash, and whether drawing may read it
(visual-communication DEC-101 points 3 and 5).

- **Its hash** (`hash_of`) is that of the file's own bytes. Where a large-file store keeps them, a
  clone may hold the store's pointer in their place, whose hash is the same file's. So the check
  compares a model it need not have, and drawing stops where only the pointer is there.
- **What drawing reads** (`problem`). One file with everything in it: a binary glTF 2 whose
  buffers and pictures lie inside, which names no address outside. Its shapes are compressed by
  meshopt or not at all, and its pictures are PNG or JPEG.
- **A model from elsewhere is data nobody here wrote.** So its own header is read before a browser
  meets it, and one that would unpack to more than `UNPACKED` bytes, or draw more than `TRIANGLES`
  triangles, is refused. Nothing in it is unpacked here.
"""

from __future__ import annotations

import json
import struct
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import assets, pictures
from _lib import location as loc
from _lib.findings import FAILS, Finding
from _lib.reading import sha256

#: What a model's name ends in.
EXTENSION = ".glb"

#: The label of the finding on a file drawing cannot read.
UNREADABLE = "model-unreadable"

#: The largest file, the most bytes its shapes and pictures may unpack to, and the most triangles
#: it may draw, each shape as often as the model places it.
LARGEST = 200 * 10**6
UNPACKED = 10**9
TRIANGLES = 20 * 10**6

#: A binary glTF: its first bytes, its version, and its two kinds of chunk.
_MAGIC, _VERSION = b"glTF", 2
_JSON, _BINARY = b"JSON", b"BIN\x00"

#: The extensions that only add to what a model looks like or packs its numbers as the loader
#: reads them. Any other a model requires is refused, and those that hide its size.
_MESHOPT = ("EXT_meshopt_compression", "KHR_meshopt_compression")
_READ = (*_MESHOPT, "KHR_mesh_quantization", "KHR_texture_transform", "KHR_lights_punctual")
_MATERIALS = ("KHR_materials_", "EXT_materials_")
_INSTANCES = "EXT_mesh_gpu_instancing"

#: The bytes a number of each type takes, and how many numbers each kind of value holds.
_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
_PARTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}

#: The bytes a pixel takes on the graphics card, with its smaller copies.
_A_PIXEL = 4 * 4 // 3 + 1

#: A JPEG's marks that give its size, and how the store's pointer names the file's hash.
_FRAMES = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
_POINTED = "oid sha256:"

#: What mends each of the two faults a tool can mend.
_UNCOMPRESSED = (
    f"save a copy without that compression in the folder named `{assets.SHARED}`, and name the copy"
)
_ONE_FILE = "export it as one `.glb` with its textures inside"


class Unreadable(Exception):
    """A file drawing cannot read as a model: why, and what mends it."""

    def __init__(self, why: str, fix: str = _ONE_FILE) -> None:
        super().__init__(why)
        self.why = why
        self.fix = fix


@dataclass(frozen=True)
class Model:
    """A model a 3D scene shows: the name its component gives it, its path, and its file's hash."""

    name: str
    path: str
    sha256: str


@dataclass(frozen=True)
class Judged:
    """A model's file judged: the model, or None where its name finds none or it cannot be read;
    and what is wrong."""

    model: Model | None
    findings: tuple[Finding, ...] = ()


def judge(root: Path, location: str, name: object, *, named: str, where: str) -> Judged:
    """The model `name` names, which `named` gives in words, at the key path `where`. A finding on
    the name lies there, and one on the file at the file."""

    def fails(code: str, why: str, fix: str, file: str = "") -> Judged:
        said = f"{named} names the model `{name}`: {why}"
        return Judged(None, (Finding(code, FAILS, said, file=file, where=where, fix=fix),))

    if not isinstance(name, str) or not assets.is_asset(name) or not name.endswith(EXTENSION):
        return fails(
            assets.NAME,
            f"a model is a `{EXTENSION}` file in an asset folder",
            f"name it by its folder's name and its path there, as `{assets.SHARED}/ship/ship.glb`",
        )
    try:
        found = assets.find(root, location, name)
    except loc.LocationRefused as exc:
        return fails(assets.FOLDER, str(exc), "")
    if isinstance(found, assets.Missing):
        return fails(found.code, found.why, found.fix)
    try:
        data = (root / found.path).read_bytes()
        held = Model(name, found.path, hash_of(data))
        if not pictures.is_pointer(data):
            check(data)
    except OSError as exc:
        return fails(UNREADABLE, f"it cannot be read: {exc.strerror or exc}", "", found.path)
    except Unreadable as unreadable:
        return fails(UNREADABLE, unreadable.why, unreadable.fix, found.path)
    return Judged(held)


def hash_of(data: bytes) -> str:
    """The hash of a model's file, of its bytes or of the pointer a large-file store keeps in
    their place. Raises Unreadable for a pointer that names none."""
    if not pictures.is_pointer(data):
        return sha256(data)
    for line in data.decode("utf-8", "replace").splitlines():
        held = line.removeprefix(_POINTED)
        if held != line and len(held) == 64:
            return held
    raise Unreadable("its large-file store's pointer names no hash", "fetch the file again")


def check(data: bytes) -> None:
    """Reads what the model's file says of itself. Raises Unreadable where drawing would not take
    it."""
    if len(data) > LARGEST:
        raise Unreadable(f"it weighs more than {LARGEST // 10**6} MB", "save a lighter one")
    try:
        gltf, binary = _chunks(data)
        _self_contained(gltf)
        _compression(gltf)
        _sizes(gltf, binary)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, struct.error) as exc:
        raise Unreadable(f"it is no whole glTF file ({type(exc).__name__}: {exc})") from exc
    except RecursionError as exc:
        raise Unreadable("its parts hold one another without end") from exc


def _chunks(data: bytes) -> tuple[Mapping[str, Any], bytes]:
    """The model's description, and the bytes of its shapes and pictures."""
    if data[:4] != _MAGIC or len(data) < 20:
        raise Unreadable("it is no binary glTF file")
    version, length = struct.unpack_from("<II", data, 4)
    if version != _VERSION or length != len(data):
        raise Unreadable("it is no whole glTF 2 file")
    size, kind = struct.unpack_from("<I4s", data, 12)
    if kind != _JSON:
        raise Unreadable("it holds no description first")
    description = json.loads(data[20 : 20 + size])
    at = 20 + size
    if at >= length:
        return description, b""
    size, kind = struct.unpack_from("<I4s", data, at)
    return description, data[at + 8 : at + 8 + size] if kind == _BINARY else b""


def _self_contained(gltf: Mapping[str, Any]) -> None:
    """Refuses a model that names an address: every buffer and picture lies in the file."""
    for kind in ("buffers", "images"):
        for each in gltf.get(kind, []):
            if "uri" in each and not str(each["uri"]).startswith("data:"):
                raise Unreadable(f"it names the outside address `{str(each['uri'])[:80]}`")


def _compression(gltf: Mapping[str, Any]) -> None:
    """Refuses an extension drawing does not read, among them every compression but meshopt's."""
    packed = [name for name in gltf.get("extensionsUsed", []) if str(name).endswith("_compression")]
    for name in (*gltf.get("extensionsRequired", []), *packed):
        if name not in _READ and not str(name).startswith(_MATERIALS):
            raise Unreadable(f"it needs `{name}`, which drawing does not read", _UNCOMPRESSED)
    if _INSTANCES in gltf.get("extensionsUsed", []):
        raise Unreadable(f"it uses `{_INSTANCES}`, which drawing does not read", _UNCOMPRESSED)


def _sizes(gltf: Mapping[str, Any], binary: bytes) -> None:
    """Refuses a model that would unpack to too much, or draw too much."""
    unpacked = sum(_unpacked(view) for view in gltf.get("bufferViews", []))
    accessors = gltf.get("accessors", [])
    unpacked += sum(
        _count(each["count"]) * _BYTES[each["componentType"]] * _PARTS[each["type"]]
        for each in accessors
    )
    for image in gltf.get("images", []):
        width, height = _pixels(image, gltf, binary)
        unpacked += width * height * _A_PIXEL
    if unpacked > UNPACKED:
        raise Unreadable(
            f"it would unpack to {unpacked // 10**6} MB, more than {UNPACKED // 10**6}",
            "save a lighter one, with fewer points or smaller pictures",
        )
    drawn = sum(_triangles(gltf["meshes"][mesh], accessors) for mesh in _placed(gltf))
    if drawn > TRIANGLES:
        raise Unreadable(f"it draws {drawn} triangles, more than {TRIANGLES}", "save a lighter one")


def _unpacked(view: Mapping[str, Any]) -> int:
    """The bytes of a stretch of the model's data, unpacked."""
    held = view.get("extensions", {})
    packed = next((held[name] for name in _MESHOPT if name in held), None)
    if packed is None:
        return _count(view["byteLength"])
    return _count(packed["count"]) * _count(packed["byteStride"])


def _count(given: object) -> int:
    """A count as a model gives it. Raises ValueError for one below nothing, which would hide what
    the others add up to."""
    if not isinstance(given, int) or given < 0:
        raise ValueError(f"`{given}` is no count")
    return given


def _placed(gltf: Mapping[str, Any]) -> Iterator[int]:
    """Each shape the model's nodes place, as often as they do."""
    return (node["mesh"] for node in gltf.get("nodes", []) if "mesh" in node)


def _triangles(mesh: Mapping[str, Any], accessors: Sequence[Mapping[str, Any]]) -> int:
    return sum(
        _count(accessors[each.get("indices", each["attributes"]["POSITION"])]["count"]) // 3
        for each in mesh["primitives"]
    )


def _pixels(image: Mapping[str, Any], gltf: Mapping[str, Any], binary: bytes) -> tuple[int, int]:
    """The width and the height a picture's own header gives."""
    if "bufferView" not in image:
        raise Unreadable("it holds a picture as text", _ONE_FILE)
    view = gltf["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    data = binary[start : start + view["byteLength"]]
    kind = pictures.kind_of(data)
    if kind == pictures.PNG:
        width, height = struct.unpack_from(">II", data, 16)
        return width, height
    if kind == pictures.JPEG:
        return _jpeg_pixels(data)
    raise Unreadable("it holds a picture that is no PNG and no JPEG", _UNCOMPRESSED)


def _jpeg_pixels(data: bytes) -> tuple[int, int]:
    at = 2
    while data[at] == 0xFF:
        mark, size = data[at + 1], struct.unpack_from(">H", data, at + 2)[0]
        if mark in _FRAMES:
            height, width = struct.unpack_from(">HH", data, at + 5)
            return width, height
        at += 2 + size
    raise ValueError("a JPEG with no size")
