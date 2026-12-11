"""The command's one loader of the tree's reader of overlay values (ADR-110 point 1).

What the agents overlay gives a category is read by one module,
`.pkit/agents/overlay_values.py`, propagated neutral code at the root of the
agents area. The adapters' deploy and runner load it in the project's tree,
where this package is not importable, so the command loads the same file from
the tree it works on rather than keeping a reading of its own (ADR-003), beside
its loader of the reader of tool access (`agent_tool_access`).

**Which tree's copy.** The project's tree, save for a command that brings a
release, which loads it from the release's `.pkit/` tree (`release=`), as it
loads the picker (`agent_definitions`).

**A command that cannot reach it** refuses that step: `Unreachable` names the
side to bring up to date, as ADR-086 point 5 has it. A check that reports rather
than refuses catches it.

**An overlay that does not read** raises `OverlayUnread`, naming why. A command
that needs a value fails with it; a check reports it as an error finding; a
report says, on the line that needed a value, that it cannot tell (ADR-110
point 1). None reads such an overlay as naming nothing.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import click

from project_kit import agent_tool_access

#: Where the agents area puts the reader, relative to a `.pkit/` tree.
READER = Path("agents") / "overlay_values.py"

#: The agents overlay, relative to the project root.
OVERLAY = Path(".pkit") / "agents" / "project" / "overlay.yaml"

#: The functions of the reader the command calls.
FUNCTIONS = (
    "read",
    "read_file",
    "placeholder",
    "named_categories",
    "reference_fields",
    "stated_mapping",
    "payload",
    "recorded_mapping",
    "differing",
    "out_of_date",
)

# Each reader loaded, by its file and the state of that file: a process parses
# each text of the overlay once, through the reader's own cache, so it loads
# each reader once.
_LOADED: dict[tuple[str, int, int], ModuleType] = {}


class Unreachable(click.ClickException):
    """The tree holds no reader of overlay values the command can call; the message
    names the fix."""


class OverlayUnread(click.ClickException):
    """The agents overlay does not read, so what it gives no category can be told;
    the message names why."""


def load(target_root: Path, *, release: Path | None = None) -> ModuleType:
    """The reader of overlay values, from *release* where given, else from the
    project's tree. Loading writes nothing into the tree. Raises `Unreachable`."""
    tree = release if release is not None else target_root / ".pkit"
    path = tree / READER
    shown = path.as_posix() if release is not None else (Path(".pkit") / READER).as_posix()
    try:
        stat = path.stat()
    except OSError:
        raise Unreachable(
            f"the tree holds no reader of the agents overlay's values at {shown}; "
            f"{agent_tool_access.fix(target_root, release)}"
        ) from None
    key = (str(path.resolve()), stat.st_mtime_ns, stat.st_size)
    if key in _LOADED:
        return _LOADED[key]
    spec = importlib.util.spec_from_file_location("pkit_agents_overlay_values", path)  # noqa: TID251  # the reader is the project's .pkit tree's own, not this package's
    if spec is None or spec.loader is None:
        raise Unreachable(
            f"{shown} cannot be loaded; {agent_tool_access.fix(target_root, release)}"
        )
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise Unreachable(
            f"{shown} cannot be loaded ({exc}); {agent_tool_access.fix(target_root, release)}"
        ) from None
    finally:
        sys.dont_write_bytecode = previous
    missing = [name for name in FUNCTIONS if not callable(getattr(module, name, None))]
    if missing:
        raise Unreachable(
            f"the reader of the agents overlay's values at {shown} has no "
            f"{', '.join(missing)}, which this command calls; "
            f"{agent_tool_access.fix(target_root, release)}"
        )
    _LOADED[key] = module
    return module


def read(target_root: Path, text: str | None = None, *, release: Path | None = None) -> Any:
    """The overlay as the reader reads it: *text* where given, such as a document a
    writer holds or the overlay at a commit, else the project's file as it stands.
    Raises `OverlayUnread` where it does not read, and `Unreachable`."""
    reader = load(target_root, release=release)
    try:
        if text is not None:
            return reader.read(text)
        return reader.read_file(target_root / OVERLAY)
    except reader.DoesNotRead as exc:
        raise OverlayUnread(unread_message(str(exc))) from None
    except (OSError, UnicodeDecodeError) as exc:
        raise OverlayUnread(
            f"the agents overlay, {OVERLAY.as_posix()}, cannot be read: {exc}"
        ) from None


def unread_message(why: str) -> str:
    """What every part says of an overlay that does not read, naming why."""
    return (
        f"the agents overlay, {OVERLAY.as_posix()}, does not read, so what it gives a "
        f"category cannot be told: {why}"
    )
