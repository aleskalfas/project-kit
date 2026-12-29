"""The reach recorder, loaded into every Python process of a traced run (ADR-114 point 2).

`sitecustomize.py` beside it imports it, and the traced run puts this folder on
`PYTHONPATH`, so every Python process the suite starts loads it, the tests' own and
every process they start that keeps the environment. It records nothing unless
`PKIT_REACH_OUT` names a folder and `PKIT_REACH_ROOT` the repository, and then it
records what the process does to the repository's files, by context: the test, the
fixture of a wider scope or the template being built when it happened. The pytest
plugin (`tests/reach/plugin.py`) switches the context; a process the suite starts
takes the context it was started in.

What it records, each a path from the repository's root:

- `run:` a file whose code ran (`sys.monitoring`, each code object once per context);
- `read:` a file opened for reading, or looked for with `os.stat`, found or not;
- `list:` a folder listed, outside a copy;
- `copy:` a file read while copying: `shutil`'s copies and the install's
  `project_kit.treecopy.refresh_owned_tree`, whose walk lists nothing;
- `hand:` a file or folder handed to a program the trace does not follow, or the
  folder it was started in;
- `spawn:` a Python process started with this recorder, which must say it started;
- `lost:` a process the trace cannot follow, such as a Python one started without the
  recorder in its environment.

It writes, into `PKIT_REACH_OUT`, a start file as it starts, and its records at
exit, before an `exec`, and where the plugin flushes them, the last marked final. A
process whose records end with no final mark lost what it did, and the map makes its
context reach every file (`tests/reach/build.py`).

It runs under every Python a test may start, so it needs only the standard library and
keeps to the syntax of 3.9. A fault of its own drops one record, never the process.
"""

from __future__ import annotations

import atexit
import contextlib
import json
import os
import shutil
import sys
import threading
import time
import uuid
from collections.abc import Callable
from typing import Any

OUT_VAR = "PKIT_REACH_OUT"
ROOT_VAR = "PKIT_REACH_ROOT"
CONTEXT_VAR = "PKIT_REACH_CONTEXT"
SPAWN_VAR = "PKIT_REACH_SPAWN"

#: Folders of the repository nothing of the suite's reach lies in: the environment,
#: git's store, the agents' workspace and the tools' caches.
EXCLUDED = (".venv/", ".git/", ".agent-workspace/", ".pytest_cache/", ".ruff_cache/")

#: Programs that run Python, which the trace follows where they keep the recorder, and
#: shells, which may start such a program.
LAUNCHERS = ("python", "pkit", "uv", "uvx", "pytest")
SHELLS = frozenset({"sh", "bash", "zsh", "dash", "env", "xargs", "make"})

#: The free tools of `sys.monitoring` the recorder may take.
TOOL_IDS = (3, 4)

_OUT = os.environ.get(OUT_VAR, "")
_ROOT = os.environ.get(ROOT_VAR, "")

RECORDS: dict[str, set[str]] = {}
_state: dict[str, Any] = {
    "context": os.environ.get(CONTEXT_VAR, ""),
    "key": "",
    "sequence": 0,
    "monitoring": None,
}
_local = threading.local()


def active() -> bool:
    """Whether this process records."""
    return bool(_OUT and _ROOT)


def current() -> str:
    return _state["context"]


def add(item: str) -> None:
    """Record `item` in the current context."""
    RECORDS.setdefault(_state["context"], set()).add(item)


def switch(context: str) -> None:
    """Record from now on in `context`, and hand it to each process started from now on.
    Each code object is recorded again in it."""
    _state["context"] = context
    os.environ[CONTEXT_VAR] = context
    monitoring = _state["monitoring"]
    if monitoring is not None:
        # A fault of the recorder's own drops a record, never the process.
        with contextlib.suppress(Exception):
            monitoring.restart_events()


def flush(final: bool = False) -> None:
    """Write what is recorded so far, and say whether it is the last of this process."""
    if not active():
        return
    contexts = {context: sorted(items) for context, items in RECORDS.items()}
    RECORDS.clear()
    _state["sequence"] += 1
    _write(
        f"rec-{_state['key']}-{_state['sequence']}.json",
        {"key": _state["key"], "final": final, "contexts": contexts},
    )


def _write(name: str, document: dict[str, Any]) -> None:
    # A fault of the recorder's own drops a record, never the process.
    with contextlib.suppress(Exception):
        partial = os.path.join(_OUT, f".{name}.part")
        with open(partial, "w", encoding="utf-8") as out:
            json.dump(document, out)
        os.replace(partial, os.path.join(_OUT, name))


def _started() -> None:
    """Name this process, and write its start file: the context and the spawn it was
    started in, and its arguments."""
    _state["key"] = f"{os.getpid()}-{time.time_ns()}"
    _state["sequence"] = 0
    _write(
        f"start-{_state['key']}.json",
        {
            "key": _state["key"],
            "context": _state["context"],
            "spawn": os.environ.get(SPAWN_VAR, ""),
            "argv": [str(a) for a in sys.argv[:4]],
        },
    )


# --- paths ------------------------------------------------------------------------------


_prefixes: list[str] = []


def relative(path: Any, base: str | None = None) -> str | None:
    """`path` from the repository's root, or None where it lies outside it or in a
    folder nothing reaches."""
    try:
        if isinstance(path, int):
            return None
        text = os.fsdecode(os.fspath(path))
        if not text or "\0" in text:
            return None
        if not os.path.isabs(text):
            text = os.path.join(base or os.getcwd(), text)
        text = os.path.normpath(text)
    except Exception:
        return None
    for prefix in _prefixes:
        if text == prefix[:-1]:
            return ""
        if text.startswith(prefix):
            found = text[len(prefix) :]
            return None if found.startswith(EXCLUDED) else found
    return None


# --- what the process does --------------------------------------------------------------


def _copying() -> bool:
    return bool(getattr(_local, "copying", False))


def _audit(event: str, args: Any) -> None:
    handler = _HANDLERS.get(event)
    if handler is None:
        return
    # A fault of the recorder's own drops a record, never the process.
    with contextlib.suppress(Exception):
        handler(args)


def _opened(args: Any) -> None:
    path, mode, flags = args
    if path is None or isinstance(path, int):
        return
    if isinstance(mode, str):
        if not ("r" in mode or "+" in mode):
            return
    elif flags is not None and flags & 3 == os.O_WRONLY:
        return
    found = relative(path)
    if found:
        add(("copy:" if _copying() else "read:") + found)


def _listed(args: Any) -> None:
    if _copying():
        return
    path = args[0] if args else None
    found = relative("." if path is None else path)
    if found is not None:
        add("list:" + found)


def _popen(args: Any) -> None:
    executable, argv, cwd, env = args
    if isinstance(argv, (str, bytes, os.PathLike)):
        argv = [argv]
    words = [
        os.fsdecode(os.fspath(a))
        for a in list(argv or [])
        if isinstance(a, (str, bytes, os.PathLike))
    ]
    program = os.path.basename(
        os.fsdecode(os.fspath(executable)) if executable else (words[0] if words else "")
    )
    _local.last_spawn = words
    target = os.environ if env is None else env
    base = None if cwd is None else os.fsdecode(os.fspath(cwd))
    launcher = program.startswith(LAUNCHERS) or program.endswith(".py")
    if OUT_VAR in target:
        spawn = uuid.uuid4().hex
        try:
            target[CONTEXT_VAR] = _state["context"]
            target[SPAWN_VAR] = spawn
        except TypeError:
            if launcher:
                add(f"lost:{program} was started where the recorder cannot name its context")
            return
        if launcher:
            add("spawn:" + spawn)
        else:
            _hand(words, base)
    elif launcher or program in SHELLS:
        add(f"lost:{program} was started without the recorder in its environment")
    else:
        _hand(words, base)


def _hand(words: list[str], base: str | None) -> None:
    """Record each path a program the trace does not follow was handed, and the folder
    it was started in."""
    folder = relative(base) if base is not None else relative(".")
    if folder is not None:
        add("hand:" + folder)
    for word in words[1:]:
        if "/" in word and not any(c.isspace() for c in word) and len(word) < 4096:
            found = relative(word, base)
            if found is not None:
                add("hand:" + found)


def _spawned_otherwise(args: Any) -> None:
    """A process started past `subprocess`, which the recorder cannot follow. The
    `os.posix_spawn` that `subprocess` itself makes is passed over."""
    argv = list(args[1]) if len(args) > 1 and isinstance(args[1], (list, tuple)) else None
    if argv is not None and [os.fsdecode(os.fspath(a)) for a in argv] == getattr(
        _local, "last_spawn", None
    ):
        return
    add("lost:a process was started past `subprocess`")


def _exec(_args: Any) -> None:
    flush(final=True)


_HANDLERS: dict[str, Callable[[Any], None]] = {
    "open": _opened,
    "os.listdir": _listed,
    "os.scandir": _listed,
    "subprocess.Popen": _popen,
    "os.posix_spawn": _spawned_otherwise,
    "os.spawn": _spawned_otherwise,
    "os.system": lambda _args: add("lost:a process was started through `os.system`"),
    "os.exec": _exec,
}


def _ran(code: Any, _offset: int) -> Any:
    found = relative(code.co_filename)
    if found:
        add("run:" + found)
    return _state["monitoring"].DISABLE


def _watch_code() -> None:
    monitoring = getattr(sys, "monitoring", None)
    if monitoring is None:
        add("lost:this Python has no `sys.monitoring`, so the code it ran is not known")
        return
    for tool in TOOL_IDS:
        try:
            monitoring.use_tool_id(tool, "pkit-reach")
        except ValueError:
            continue
        monitoring.register_callback(tool, monitoring.events.PY_START, _ran)
        monitoring.set_events(tool, monitoring.events.PY_START)
        _state["monitoring"] = monitoring
        return
    add("lost:no tool of `sys.monitoring` was free, so the code it ran is not known")


def _while_copying(function: Callable[..., Any]) -> Callable[..., Any]:
    def copying(*args: Any, **kwargs: Any) -> Any:
        before = _copying()
        _local.copying = True
        try:
            return function(*args, **kwargs)
        finally:
            _local.copying = before

    return copying


def _watch_stat() -> None:
    """Record each path looked for through `os.stat`, found or not. The import system
    calls its own `stat`, which this leaves alone."""
    original = os.stat

    def stat(path: Any, *args: Any, **kwargs: Any) -> Any:
        if not kwargs.get("dir_fd"):
            found = relative(path)
            if found:
                add(("copy:" if _copying() else "read:") + found)
        return original(path, *args, **kwargs)

    for kept in (os.supports_fd, os.supports_dir_fd, os.supports_follow_symlinks):
        if original in kept:
            kept.add(stat)
    os.stat = stat


def _watch_install_copy() -> None:
    """Mark the install's copy of a tree as copying, so its walk lists nothing, once
    `project_kit.treecopy` is imported."""
    import importlib.abc
    import importlib.util

    class Finder(importlib.abc.MetaPathFinder):
        def find_spec(self, name: str, path: Any = None, target: Any = None) -> Any:
            if name != "project_kit.treecopy":
                return None
            sys.meta_path.remove(self)
            try:
                spec = importlib.util.find_spec(name)
            finally:
                sys.meta_path.insert(0, self)
            if spec is None or spec.loader is None:
                return spec
            run = spec.loader.exec_module

            def exec_module(module: Any) -> None:
                run(module)
                module.refresh_owned_tree = _while_copying(module.refresh_owned_tree)

            spec.loader.exec_module = exec_module  # pyright: ignore[reportAttributeAccessIssue]  # wraps the loading of this one module
            return spec

    sys.meta_path.insert(0, Finder())


def _forked() -> None:
    RECORDS.clear()
    _started()


def _start() -> None:
    if not active():
        return
    root = os.path.normpath(_ROOT)
    _prefixes.extend({root + os.sep, os.path.realpath(root) + os.sep})
    _started()
    shutil.copyfile = _while_copying(shutil.copyfile)
    shutil.copy2 = _while_copying(shutil.copy2)
    shutil.copytree = _while_copying(shutil.copytree)
    _watch_stat()
    _watch_install_copy()
    _watch_code()
    if sys.argv and sys.argv[0] and os.path.isfile(sys.argv[0]):
        found = relative(sys.argv[0])
        if found:
            add("run:" + found)
    sys.addaudithook(_audit)
    atexit.register(flush, True)
    os.register_at_fork(after_in_child=_forked)


_start()
