"""The pinned files of three.js that draw a 3D scene, and where they come from
(visual-communication DEC-099 point 2).

- **A pin** is a set of files known to draw together: three.js, its path tracer, `three-mesh-bvh`,
  the denoiser and its weights. The capability ships each as data (`made_scene/pins/<pin>.json`):
  of each package, its version, its licence and the hash of its archive, and the hash of each file
  drawing may load. It keeps every pin it shipped, and `NEWEST` names the one for a new scene.
- **A 3D scene's file names its pin** by one line of its own, `export const pin = "three-187";`
  (`named_by`), read as text, since the command never runs the file.
- **Fetched on purpose,** by one command, from npm's registry alone (`REGISTRY`), each archive
  checked against its pin before anything in it is read, and only the pin's own files kept, in
  the clone's local folder (`folder`), uncommitted.
- **Drawing fetches nothing.** It stops where a file is missing or is not the pin's (`wanting`).
- **The seam** is `get`: one request, its answer's bytes. A test replaces it.
"""

from __future__ import annotations

import base64
import functools
import hashlib
import io
import json
import re
import tarfile
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib.root import LOCAL

#: The one host the command reads.
REGISTRY = "https://registry.npmjs.org"

#: The pin a new 3D scene is written for.
NEWEST = "three-187"

#: Where the capability ships its pins, and where a clone keeps their files.
SHIPPED = Path(__file__).parent / "made_scene" / "pins"
KEPT = f"{LOCAL}/three"

#: The command that fetches them, as a stop names it.
FETCH = "pkit visual fetch-three"

#: How long one request may take, in seconds, and the largest archive taken, in bytes.
TIMEOUT = 120
LARGEST = 200 * 10**6

#: The line of a 3D scene's file that names its pin.
_PIN = re.compile(r"^export\s+const\s+pin\s*=\s*([\"'])([a-z0-9-]+)\1\s*;?\s*$", re.MULTILINE)


class Unfetched(Exception):
    """A pin's files that could not be fetched; the message says why. Nothing was kept."""


class Unheld(Exception):
    """Code that names no pin the capability ships, or one whose files the clone lacks; the message
    says which, and what to do."""


@dataclass(frozen=True)
class Package:
    """A package of a pin: its name, its version and its licence, the hash of its archive, as
    npm writes one, and each file kept of it, by its path there, with its SHA-256."""

    name: str
    version: str
    licence: str
    integrity: str
    files: Mapping[str, str]

    @property
    def address(self) -> str:
        """Where the registry holds its archive."""
        return f"{REGISTRY}/{self.name}/-/{self.name}-{self.version}.tgz"


@dataclass(frozen=True)
class Pin:
    """A set of files known to draw together."""

    name: str
    packages: tuple[Package, ...]

    def files(self) -> dict[str, str]:
        """Each file's hash, by its package's name and its path there."""
        return {
            f"{package.name}/{path}": sha256
            for package in self.packages
            for path, sha256 in package.files.items()
        }


def names() -> list[str]:
    """The pins the capability ships, by name."""
    return sorted(path.stem for path in SHIPPED.glob("*.json"))


@functools.cache
def pin(name: str) -> Pin:
    """The pin `name`. Raises KeyError where the capability ships none of that name."""
    if name not in names():
        raise KeyError(name)
    data = json.loads((SHIPPED / f"{name}.json").read_text(encoding="utf-8"))
    return Pin(name, tuple(Package(**package) for package in data["packages"]))


def named_by(source: str) -> str | None:
    """The pin the text of a 3D scene's file names; None where it names none."""
    found = _PIN.search(source)
    return found[2] if found else None


def folder(root: Path, name: str) -> Path:
    """Where the clone keeps the files of the pin `name`."""
    return root / KEPT / name


def wanting(root: Path, held: Pin) -> list[str]:
    """Each file of the pin `held` that the clone lacks, or holds changed."""
    at = folder(root, held.name)
    return [
        name
        for name, sha256 in held.files().items()
        if not (at / name).is_file()
        or hashlib.sha256((at / name).read_bytes()).hexdigest() != sha256
    ]


def held_by(root: Path, source: str) -> Pin:
    """The pin the code `source` names, with each of its files in the clone. Raises Unheld."""
    name = named_by(source)
    if name not in names():
        raise Unheld(
            f'it names no pin of three.js: write the line `export const pin = "{NEWEST}";`'
        )
    held = pin(name)
    lacking = len(wanting(root, held))
    if lacking:
        raise Unheld(
            f"this clone lacks {lacking} of the files of the pin `{name}`: run `{FETCH} {name}`, "
            f"which reaches {REGISTRY}, then run this again"
        )
    return held


def fetch(root: Path, held: Pin) -> int:
    """Fetch the pin `held` into the clone, and give how many files were written: none where it
    holds them all. Raises Unfetched, writing nothing, for an answer that is not the pin's."""
    wanted = set(wanting(root, held))
    found: dict[str, bytes] = {}
    for package in held.packages:
        mine = {path for path in package.files if f"{package.name}/{path}" in wanted}
        if mine:
            read = unpacked(package.address, package.integrity)
            found.update(_checked(package, mine, read))
    at = folder(root, held.name)
    for name, data in found.items():
        (at / name).parent.mkdir(parents=True, exist_ok=True)
        (at / name).write_bytes(data)
    return len(found)


def _checked(package: Package, paths: set[str], read: Mapping[str, bytes]) -> dict[str, bytes]:
    for path in paths:
        if hashlib.sha256(read.get(path, b"")).hexdigest() != package.files[path]:
            raise Unfetched(f"`{path}` of {package.name} {package.version} is not the pin's file")
    return {f"{package.name}/{path}": read[path] for path in paths}


def unpacked(address: str, integrity: str) -> dict[str, bytes]:
    """Each file of the archive at `address`, by its path in the package, read in memory once the
    archive's hash is `integrity`. Raises Unfetched."""
    data = get(address)
    if integrity_of(data) != integrity:
        raise Unfetched(f"the archive at {address} is not the one pinned: its hash differs")
    found: dict[str, bytes] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            for member in archive:
                held = archive.extractfile(member) if member.isfile() else None
                if held is not None:
                    found[member.name.partition("/")[2]] = held.read()
    except (tarfile.TarError, OSError, EOFError) as exc:
        raise Unfetched(f"the archive at {address} cannot be read: {exc}") from exc
    return found


def integrity_of(data: bytes) -> str:
    """The hash of an archive, as npm writes one."""
    return f"sha512-{base64.b64encode(hashlib.sha512(data).digest()).decode('ascii')}"


def get(address: str) -> bytes:
    """The body of the registry's answer to a GET of `address`. Raises Unfetched."""
    if not address.startswith(f"{REGISTRY}/"):
        raise Unfetched(f"{address} does not lie in npm's registry")
    request = urllib.request.Request(address, headers={"User-Agent": "pkit-visual-fetch-three"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
            data = answer.read(LARGEST + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise Unfetched(f"npm's registry could not be read at {address}: {exc}") from exc
    if len(data) > LARGEST:
        raise Unfetched(f"the archive at {address} is larger than any pin's")
    return data
