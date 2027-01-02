"""A 3D model made in three.js, saved as one file in the asset folder named `shared`
(visual-communication DEC-101 point 3).

Its source is code, which the browser runs shut off, as a 3D scene's (`shut_browser`), with the pin
the source names. What the page saves of it is `made_scene/save.js`.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path

from _lib import assets, models, shut_browser, three_pins
from _lib.files import FileError, refuse_links
from _lib.made_scene import runtime
from _lib.root import LOCAL

#: How long the page may take to be ready, in seconds, and the model to be made and written.
READY_SECONDS = 60.0
SAVE_SECONDS = 300.0

#: Calls the page's saving.
_SAVE = '() => window.pkit.run("/save.js", "save")'


class Refused(Exception):
    """A model that is not saved, nothing written; the message says why."""


@dataclass(frozen=True)
class Lost:
    """An object or a material the file does not hold whole, in words, and each part of it that is
    lost: a material's kind, a node, or a setting, as three.js names it."""

    thing: str
    parts: tuple[str, ...]


@dataclass(frozen=True)
class Saved:
    """A model as its file holds it, and each thing that lost a part."""

    data: bytes
    lost: tuple[Lost, ...]


def target(root: Path, location: str, name: str, *, replace: bool) -> Path:
    """Where the model `name` is written. Raises Refused for a name outside the folder `shared`,
    and for a file already there unless `replace`; LocationRefused where the configuration cannot
    be read."""
    folder, _, within = name.partition("/")
    problem = assets.name_shape(name)
    if problem is None and (folder != assets.SHARED or not within.endswith(models.EXTENSION)):
        problem = f"a model is saved as `{assets.SHARED}/<path>{models.EXTENSION}`"
    if problem is not None:
        raise Refused(f"the model's name `{name}`: {problem}")
    held = assets.folders(root, location).get(assets.SHARED)
    if held is None:
        raise Refused(
            f"the folder the configuration names `{assets.SHARED}` cannot hold assets: "
            f"`pkit visual check` says why"
        )
    path = root / held / within
    try:
        refuse_links(root, path)
    except FileError as exc:
        raise Refused(str(exc)) from exc
    if path.exists() and not (replace and path.is_file()):
        shown = path.relative_to(root).as_posix()
        raise Refused(f"`{shown}` is there already: name another, or write over it with --replace")
    return path


def made(root: Path, browser: Path, source: Path) -> Saved:
    """The model the code of the file `source` makes. Raises Refused, and chromium.Stopped where
    the browser does not run it."""
    try:
        code = source.read_bytes()
    except OSError as exc:
        raise Refused(f"{source} cannot be read: {exc.strerror or exc}") from exc
    try:
        pin = three_pins.held_by(root, code.decode("utf-8", "replace"))
    except three_pins.Unheld as exc:
        raise Refused(f"{source}: {exc}") from exc
    served = runtime.served(root, pin, code, {})
    (root / LOCAL).mkdir(parents=True, exist_ok=True)
    with shut_browser.serving(browser, root / LOCAL, served) as (started, _):
        started.ask(runtime.READY, within=READY_SECONDS)
        given = started.ask(_SAVE, within=SAVE_SECONDS)
        if started.refused:
            refused = ", ".join(dict.fromkeys(started.refused))
            raise Refused(f"{source} asked for {refused}, which was refused")
    if "refused" in given:
        why = "; ".join(dict.fromkeys(given["refused"]))
        raise Refused(f"the model {source} makes cannot be saved as it is: {why}")
    data = base64.b64decode(given["data"])
    try:
        models.check(data)
    except models.Unreadable as exc:
        raise Refused(f"drawing could not read the model {source} makes: {exc.why}") from exc
    lost = [Lost(each["thing"], tuple(each["parts"])) for each in given["lost"]]
    return Saved(data, tuple(dict.fromkeys(lost)))
