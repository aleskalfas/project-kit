"""The command's interpreter: the answer to the request for the packages the project's files name
and lock, the locks that no longer fit those files, the packages its check tools and tests run,
and the plugins those tools would load ([software-engineering:DEC-016-technology-choices]
point 3).

What it cannot read it names, under `unread` or `plugins_unknown`, so the check of libraries
never takes a list for whole that is not.
"""

from __future__ import annotations

import os
import posixpath
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

from _lib import (
    declared,
    lock_fit,
    locks,
    own_packages,
    plugins,
    program,
    taken_from,
    toml_texts,
    tools,
)
from _lib.declared import PROJECT, Declared
from _lib.locks import Lock
from _lib.names import FormError, normal

#: What a package installed in the project's environment is declared for.
_INSTALLED = (declared.CODE, declared.CHECKS)

#: The bundle's entry that reads TOML on the project's interpreter.
TOML_ENTRY = "toml"

#: The check tools known by name, so one is found where a project declares it for its code.
KNOWN_TOOLS = frozenset(
    [
        "bandit",
        "basedpyright",
        "black",
        "coverage",
        "flake8",
        "hypothesis",
        "isort",
        "mypy",
        "nox",
        "pre-commit",
        "pylint",
        "pyright",
        "pytest",
        "ruff",
        "tox",
        "ty",
        "vulture",
    ]
)

_SETUP_WORDS = re.compile(r"\b(?:install|setup|tests|extras)_require", re.MULTILINE)
_TOX_WORDS = re.compile(r"^\s*(?:deps|requires)\s*=", re.MULTILINE)
_CONDA_WORDS = re.compile(r"^dependencies:", re.MULTILINE)

#: The files that may name packages in a form this command does not read, by the pattern of
#: their names, and the words that say one does; none where its name alone says it.
UNREAD: tuple[tuple[str, re.Pattern[str] | None], ...] = (
    ("*requirements*.txt", None),
    ("*requirements*.in", None),
    ("Pipfile", None),
    ("Pipfile.lock", None),
    ("pylock.toml", None),
    ("pylock.*.toml", None),
    ("*.py.lock", None),
    ("setup.py", _SETUP_WORDS),
    ("setup.cfg", _SETUP_WORDS),
    ("tox.ini", _TOX_WORDS),
    ("environment.y*ml", _CONDA_WORDS),
)


@dataclass
class _Read:
    """What the tree's files hold, as they are read."""

    declared: dict[str, list[Declared]] = field(default_factory=dict)
    #: The document of each file of `declared`, and of each `uv.toml`, by its path.
    documents: dict[str, dict[str, Any]] = field(default_factory=dict)
    settings: dict[str, dict[str, Any]] = field(default_factory=dict)
    locks: list[Lock] = field(default_factory=list)
    unread: list[dict[str, str]] = field(default_factory=list)
    #: Each `pyproject.toml` none of whose packages were read.
    failed: list[str] = field(default_factory=list)

    def leave(self, file: str, why: str) -> None:
        self.unread.append({"file": file, "why": why})

    def fail(self, file: str, why: str) -> None:
        self.leave(file, why)
        if posixpath.basename(file) == PROJECT:
            self.failed.append(file)


def answer(data: Mapping[str, Any], located: tools.Located) -> dict[str, Any]:
    """The answer for the tree the input names (module docstring)."""
    tree = Path(str(data["tree"]))
    checkouts = [str(c) for c in data.get("checkouts") or []]
    read = _Read()
    texts = _texts(tree, checkouts, read)
    parsed = _parsed(texts, located, tree)
    _read_documents(parsed, read)
    for marker in program.environments(tree, checkouts):
        read.leave(marker, "it marks an environment, whose files this command does not read")
    packages = plugins.installed(located, tree)
    pinned = [p for lock in read.locks for p in lock.pinned]
    direct = _direct(read)
    # A build and a script run in environments of their own, beside no check tool.
    unpinned = [d["package"] for d in direct if d["lock"] is None and d["purpose"] in _INSTALLED]
    return {
        "dependencies": {
            "files": sorted([*read.declared, *(lock.path for lock in read.locks)]),
            "unread": sorted(read.unread, key=lambda u: (u["file"], u["why"])),
            "direct": direct,
            "locked": [entry for lock in read.locks for entry in _locked(lock, read)],
            "stale": _stale(parsed, read, tree),
            "names": [{"name": n, "package": normal(n)} for n in data.get("names") or []],
            "plugins": plugins.declared(packages or [], tree),
            "plugins_unknown": plugins.unknown(pinned, unpinned, packages),
        }
    }


# --- the files ------------------------------------------------------------------------------


def _texts(tree: Path, checkouts: list[str], read: _Read) -> dict[str, str]:
    """The TOML of each file that names or pins packages, a script's its block, and in `read`
    each that does so in a form this command does not read."""
    texts: dict[str, str] = {}
    for file in program.outside_environments(tree, program.files(tree, checkouts, ("",))):
        name = posixpath.basename(file)
        whole = name in (PROJECT, taken_from.UV_SETTINGS) or name in locks.READERS
        patterns = [words for pattern, words in UNREAD if fnmatch(name, pattern)]
        if not (whole or patterns or name.endswith(program.SUFFIX)):
            continue
        try:
            text = (tree / file).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            read.fail(file, f"it cannot be read: {exc}")
            continue
        if any(words is None or words.search(text) for words in patterns):
            read.leave(file, "it names packages in a form this command does not read")
        block = declared.script_block(text) if name.endswith(program.SUFFIX) else None
        if whole or block is not None:
            texts[file] = text if whole else str(block)
    return texts


def _parsed(texts: dict[str, str], located: tools.Located, tree: Path) -> dict[str, dict[str, Any]]:
    """Each text's document, read by this interpreter or else by the project's."""
    if not texts:
        return {}
    if toml_texts.available():
        return toml_texts.read(texts)
    if located.python is None:
        raise tools.NoAnswer(
            "reading the project's dependency files needs Python 3.11 or newer, as `python3` "
            "or in the project's environment"
        )
    return tools.run_python(located.python, tree, TOML_ENTRY, {"texts": texts})


def _read_documents(parsed: dict[str, dict[str, Any]], read: _Read) -> None:
    for file, found in parsed.items():
        if "problem" in found:
            read.fail(file, found["problem"])
            continue
        document = found["document"]
        name = posixpath.basename(file)
        try:
            if name in locks.READERS:
                beside = posixpath.join(posixpath.dirname(file), PROJECT)
                project = parsed.get(beside, {}).get("document", {})
                read.locks.append(locks.read(file, document, project))
            elif name == taken_from.UV_SETTINGS:
                _read_settings(file, document, read)
            else:
                taken_from.check(document)
                is_project = name == PROJECT
                by = declared.by_project if is_project else declared.by_script
                read.declared[file] = by(document)
                read.documents[file] = document
                for why in declared.gaps(document) if is_project else []:
                    read.leave(file, why)
        except FormError as exc:
            read.fail(file, f"it holds a form this command does not read: {exc}")


def _read_settings(file: str, document: dict[str, Any], read: _Read) -> None:
    """uv's settings in a file of their own. No lock is compared with them, so one that says
    where packages are taken from is named."""
    named = taken_from.named_in(document)
    read.settings[file] = document
    if named:
        said = ", ".join(f"`{key}`" for key in named)
        read.leave(
            file,
            f"its {said} says where uv takes packages from, which this command does not "
            "compare with a lock file",
        )


def _stale(parsed: dict[str, dict[str, Any]], read: _Read, tree: Path) -> list[dict[str, str]]:
    """Each lock that no longer fits what the files ask for, with why."""
    documents = {file: found["document"] for file, found in parsed.items() if "document" in found}
    documents |= _linked(documents, read, tree)
    why = {lock.path: lock_fit.why_stale(lock, documents) for lock in read.locks}
    return [{"file": file, "why": said} for file, said in sorted(why.items()) if said]


def _linked(documents: dict[str, Any], read: _Read, tree: Path) -> dict[str, Any]:
    """The document of each package that a lock names in a linked folder, where the tree holds
    the file itself elsewhere."""
    root = os.path.realpath(tree)
    named = {
        posixpath.normpath(posixpath.join(f, PROJECT)) for k in read.locks for f in k.own.values()
    }
    held = {file: os.path.relpath(os.path.realpath(tree / file), root) for file in named}
    return {file: documents[real] for file, real in held.items() if real in documents}


# --- the packages ---------------------------------------------------------------------------


def _governing(file: str, read: _Read) -> list[Lock]:
    """The locks that pin what the `pyproject.toml` at `file` declares: those beside it, or
    those of the workspace it is a member of."""
    folder = posixpath.dirname(file)
    beside = [lock for lock in read.locks if lock.folder == folder]
    member = posixpath.normpath(folder)
    return beside or [lock for lock in read.locks if member in lock.own.values()]


def _direct(read: _Read) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    files = taken_from.Files(read.documents, read.settings)
    own = own_packages.OwnPackages(read.documents)
    for file, found in sorted(read.declared.items()):
        governing = _governing(file, read)
        others = [d for d in found if not own.holds(d, file, governing)]
        for d in taken_from.placed(others, file, files):
            # A build and a script each install their own packages, whatever the lock pins.
            pinning = governing if d.purpose in _INSTALLED else []
            entries.append(
                {
                    "package": d.package,
                    "name": d.name,
                    "file": file,
                    "purpose": d.purpose,
                    "requirement": d.requirement,
                    "lock": next((lk.path for lk in pinning if lk.pins(d.package)), None),
                }
            )
    return entries


def _locked(lock: Lock, read: _Read) -> list[dict[str, Any]]:
    of_checks = _of_checks(lock, read)
    return [
        {
            "package": p.package,
            "version": p.version,
            "source": {"kind": p.kind, "address": p.address},
            "digests": None if p.digests is None else list(p.digests),
            "lock": lock.path,
            "checks": p.package in of_checks,
        }
        for p in lock.pinned
    ]


def _of_checks(lock: Lock, read: _Read) -> set[str]:
    """The packages the check tools and the tests run: those declared for them, those known as
    check tools, and each package one of these brings in; every one where the project's own
    file, which would say, was not read."""
    beside = posixpath.join(lock.folder, PROJECT)
    projects = {posixpath.normpath(posixpath.join(f, PROJECT)) for f in lock.own.values()}
    if beside not in read.declared or projects.intersection(read.failed):
        return {p.package for p in lock.pinned}
    waiting = {p.package for p in lock.pinned} & KNOWN_TOOLS
    for file, found in read.declared.items():
        if lock in _governing(file, read):
            waiting |= {d.package for d in found if d.purpose == declared.CHECKS}
    brings: dict[str, set[str]] = {}
    for p in lock.pinned:
        brings.setdefault(p.package, set()).update(p.brings)
    reached: set[str] = set()
    while waiting:
        package = waiting.pop()
        if package not in reached:
            reached.add(package)
            waiting |= brings.get(package, set())
    return reached
