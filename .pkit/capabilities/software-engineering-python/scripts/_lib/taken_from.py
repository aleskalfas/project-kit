"""The command's interpreter: what a project's files say, beside a package they declare, of where
it, or any package, is taken from and at which versions
([software-engineering:DEC-016-technology-choices] point 3): the file itself, the root of the
uv workspace it is in, and each `uv.toml` at or above its folder.
"""

from __future__ import annotations

import json
import posixpath
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from _lib import tables, uv_workspace
from _lib.declared import Declared
from _lib.names import normal

#: The file uv takes its settings from in place of the `[tool.uv]` beside it.
UV_SETTINGS = "uv.toml"

#: uv's settings that say, for every package, where it is taken from or at which version, so
#: what an unlocked package resolves to changes with them.
_UV_RESOLUTION = (
    "build-constraint-dependencies",
    "constraint-dependencies",
    "extra-index-url",
    "find-links",
    "index",
    "index-strategy",
    "index-url",
    "no-index",
    "no-sources",
    "no-sources-package",
    "override-dependencies",
)


@dataclass(frozen=True)
class Files:
    """The project's files that were read, each one's document by its path: `documents`, those
    that declare packages, and `settings`, each `uv.toml`."""

    documents: Mapping[str, Mapping[str, Any]]
    settings: Mapping[str, Mapping[str, Any]]


def check(document: Mapping[str, Any]) -> None:
    """Raise `FormError` where a file that declares packages gives one of these settings in a
    form this command does not read, so the code past this point trusts it."""
    _in_file(document, "")
    uv_workspace.check(document)


def named_in(settings: Mapping[str, Any]) -> list[str]:
    """The settings of a `uv.toml` that say where packages are taken from, those for `uv pip`
    among them."""
    of_pip = tables.table(settings, "pip")
    return [key for key in _UV_RESOLUTION if key in settings] + [
        f"pip.{key}" for key in _UV_RESOLUTION if key in of_pip
    ]


def placed(found: list[Declared], file: str, files: Files) -> list[Declared]:
    """Each package `file` declares, with what is said beside it in what it asks for."""
    folder = posixpath.dirname(file)
    readings = uv_workspace.givers_as_read(files.documents, file)
    above = [giver for giver in max(readings, key=len) if giver.folder != folder]
    over = {at: held for at, held in files.settings.items() if _is_over(at, folder)}
    placed_ones: list[Declared] = []
    for d in found:
        elsewhere = {giver.file: _of_uv(giver.uv, d.package) for giver in above}
        elsewhere.update({at: _of_uv(held, d.package) for at, held in over.items()})
        said = _in_file(files.documents[file], d.package)
        said.update({at: held for at, held in elsewhere.items() if held})
        placed_ones.append(_with(d, said))
    return placed_ones


def _with(declared: Declared, said: Mapping[str, Any]) -> Declared:
    if not said:
        return declared
    beside = json.dumps(said, sort_keys=True, default=str)
    return replace(declared, requirement=f"{declared.requirement}, under {beside}")


def _in_file(document: Mapping[str, Any], package: str) -> dict[str, Any]:
    tool = tables.table(document, "tool")
    said = _of_uv(tables.table(tool, "uv"), package)
    for manager in ("poetry", "pdm"):
        of_manager = tables.table(tool, manager)
        if "source" in of_manager:
            said[f"{manager}.source"] = of_manager["source"]
    return said


def _of_uv(uv: Mapping[str, Any], package: str) -> dict[str, Any]:
    said: dict[str, Any] = {key: uv[key] for key in _UV_RESOLUTION if key in uv}
    sources = tables.table(uv, "sources")
    said.update({f"sources.{n}": sources[n] for n in sources if normal(n) == package})
    return said


def _is_over(file: str, folder: str) -> bool:
    at = posixpath.dirname(file)
    return at == "" or f"{folder}/".startswith(f"{at}/")
