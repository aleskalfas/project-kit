"""The browser a project names in the capability's configuration (visual-communication DEC-020
point 7), for each command that has one draw: a look, and the producer of drawings."""

from __future__ import annotations

from pathlib import Path

from _lib import pipeline as pl
from _lib.reading import ReadError, read_yaml
from _lib.root import CONFIG

#: The configuration's key that names the browser the HTML renderer's pages are drawn
#: through, in place of the first one found (DEC-020 point 7).
BROWSER_KEY = "browser"


def browser_named(root: Path) -> Path | None:
    """The browser the configuration names under `BROWSER_KEY`, or None, where the step takes
    the first it finds (DEC-020 point 7). No flag and no environment variable names one, so
    the choice lies in a file the project reviews. A path that starts `~/` lies in the home
    folder, and a relative one below the project root. Raises Refused where the configuration
    cannot be read, or names no path there."""
    target = root / CONFIG
    if not target.is_file():
        return None
    try:
        data = read_yaml(target)
    except ReadError as exc:
        raise pl.Refused(f"{CONFIG} cannot be read: {exc}") from exc
    if data is None:
        return None
    if not isinstance(data, dict):
        raise pl.Refused(f"{CONFIG} is not a mapping; fix it first")
    if BROWSER_KEY not in data:
        return None
    value = data[BROWSER_KEY]
    if not isinstance(value, str) or not value:
        raise pl.Refused(
            f"{CONFIG} records `{BROWSER_KEY}: {value!r}`, which names no program: write the "
            f"path of the browser there, or remove the line"
        )
    path = Path(value).expanduser()
    return path if path.is_absolute() else root / path
