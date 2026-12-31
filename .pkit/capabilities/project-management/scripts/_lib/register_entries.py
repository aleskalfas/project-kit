"""What an entry of a clone's register of runs says ([pkit:ADR-100] point 5, "What an
entry says"; [pkit:ADR-125] points 2 and 3).

A run of the review or the drift command on the agent's call has one entry
(:class:`RunEntry`), and a lead's helper one (:class:`HelperEntry`). Each is a file of its
own, whose name says its kind, and the register is those files, with no list of them. A
run's entry has a lock beside it (:func:`lock_of`).

What an entry holds is written where a sandboxed command writes. So its texts are shown to
people as data, its ids are shown and never acted on, and a file that is not what this code
writes raises :class:`Unreadable`, which says nothing of what the file holds.

Pure: it reads and writes no file.
"""

from __future__ import annotations

import json
import re
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

from _lib import document_keys as keys

#: The version of an entry this code writes and reads.
VERSION = 1

#: The register's own lock, which every command that counts or enters takes. Each name
#: here ends in `.json`, so the capability's `runtime_ignore` glob keeps it out of
#: version control in a project whose ignore file an earlier release rendered too.
REGISTER_LOCK = "register-lock.json"

_ID = "[0-9a-f]{12}"
_RUN = re.compile(rf"(run-{_ID})\.json")
_HELPER = re.compile(rf"(helper-{_ID})\.json")
_RUN_LOCK = re.compile(rf"(run-{_ID})-lock\.json")
_HELPER_NAME = re.compile(rf"helper-{_ID}")


class Unreadable(Exception):
    """The file is no entry this code writes."""


@dataclass(frozen=True)
class Process:
    """One process an entry lives by: what it runs, ``what``; its ``pid``, for a person
    alone; and the ``name`` the backbone gave it, None with why."""

    what: str
    pid: int | None
    name: str | None
    why: str | None = None


@dataclass(frozen=True)
class RunEntry:
    """A run of the review or the drift command: ``what`` it is, the ``slots`` it holds,
    the ``command``'s process, the ``parts`` it has going (each reviewer's or fixer's run
    command), the ``boot`` it was entered in, when it was ``entered``, and the entry of the
    ``helper`` it runs within, None for one that runs within none."""

    name: str
    what: str
    slots: int
    command: Process
    boot: str | None
    entered: str
    parts: tuple[Process, ...] = ()
    helper: str | None = None

    @property
    def processes(self) -> tuple[Process, ...]:
        return (self.command, *self.parts)

    def with_part(self, part: Process) -> RunEntry:
        return replace(self, parts=(*self.parts, part))

    def without_part(self, pid: int) -> RunEntry:
        return replace(self, parts=tuple(p for p in self.parts if p.pid != pid))


@dataclass(frozen=True)
class HelperEntry:
    """A lead's helper: what its lead ``called`` it, its ``share`` of the slots, held whole
    while the entry stands, the process of the ``session`` that dispatched it, and when it
    was ``entered``."""

    name: str
    called: str
    share: int
    session: Process
    entered: str

    @property
    def processes(self) -> tuple[Process, ...]:
        return (self.session,)


Entry = RunEntry | HelperEntry


# ---- the names ---------------------------------------------------------------------


def new_run() -> str:
    return f"run-{secrets.token_hex(6)}"


def new_helper() -> str:
    return f"helper-{secrets.token_hex(6)}"


def is_helper(name: str) -> bool:
    """Whether ``name`` is of the form a helper's entry is given."""
    return _HELPER_NAME.fullmatch(name) is not None


def file_of(name: str) -> str:
    """The file of the entry ``name``."""
    return f"{name}.json"


def lock_of(run: str) -> str:
    """The lock of the run's entry ``run``."""
    return f"{run}-lock.json"


def entry_named_by(file: str) -> str | None:
    """The entry the file ``file`` is, by its name, or None for a file that is none."""
    found = _RUN.fullmatch(file) or _HELPER.fullmatch(file)
    return found.group(1) if found else None


def run_locked_by(file: str) -> str | None:
    """The run whose lock the file ``file`` is, by its name, or None."""
    found = _RUN_LOCK.fullmatch(file)
    return found.group(1) if found else None


# ---- the file ----------------------------------------------------------------------


def written(entry: Entry) -> bytes:
    """The entry as its file holds it."""
    document: dict[str, Any] = {"schema_version": VERSION, "entered": entry.entered}
    if isinstance(entry, RunEntry):
        document |= {
            "what": entry.what,
            "slots": entry.slots,
            "boot": entry.boot,
            "helper": entry.helper,
            "command": _process_document(entry.command),
            "parts": [_process_document(part) for part in entry.parts],
        }
    else:
        document |= {
            "called": entry.called,
            "share": entry.share,
            "session": _process_document(entry.session),
        }
    return (json.dumps(document, sort_keys=True) + "\n").encode()


def read(name: str, held: bytes) -> Entry:
    """The entry ``name`` from what its file held."""
    try:
        document = json.loads(held.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise Unreadable from exc
    if not isinstance(document, Mapping) or document.get("schema_version") != VERSION:
        raise Unreadable
    try:
        return _helper(name, document) if is_helper(name) else _run(name, document)
    except keys.Untold as exc:
        raise Unreadable from exc


def _run(name: str, document: Mapping[str, Any]) -> RunEntry:
    helper = keys.text_or_null(document, "helper", "")
    if helper is not None and not is_helper(helper):
        raise Unreadable
    return RunEntry(
        name=name,
        what=keys.text(document, "what", ""),
        slots=_count(document, "slots", least=0),
        command=_process(keys.mapping(document, "command", ""), "command"),
        boot=keys.text_or_null(document, "boot", ""),
        entered=keys.text(document, "entered", ""),
        parts=tuple(_process(part, where) for where, part in keys.objects(document, "parts", "")),
        helper=helper,
    )


def _helper(name: str, document: Mapping[str, Any]) -> HelperEntry:
    return HelperEntry(
        name=name,
        called=keys.text(document, "called", ""),
        share=_count(document, "share", least=1),
        session=_process(keys.mapping(document, "session", ""), "session"),
        entered=keys.text(document, "entered", ""),
    )


def _count(document: Mapping[str, Any], key: str, *, least: int) -> int:
    found = keys.number(document, key, "")
    if found < least:
        raise Unreadable
    return found


def _process(entry: Mapping[str, Any], where: str) -> Process:
    return Process(
        what=keys.text(entry, "what", where),
        pid=keys.number_or_null(entry, "pid", where),
        name=keys.text_or_null(entry, "name", where),
        why=keys.text_or_null(entry, "why", where),
    )


def _process_document(process: Process) -> dict[str, Any]:
    return {
        "what": process.what,
        "pid": process.pid,
        "name": process.name,
        "why": process.why,
    }
