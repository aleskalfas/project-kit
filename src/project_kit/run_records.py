"""The backbone's record of each working run (ADR-100 point 2, ADR-134 point 2).

A record lies in the run's settings folder, in the backbone's run root, which no
sandboxed command of the run writes:

    <run root>/records/<the caller's clone>/<the Task>/<the run's id>/record.json

- **Keyed** by the caller's clone, by a digest of its real path, by the Task, a name the
  caller gives, and by the run's id, which the backbone gives and orders: the latest
  record is the one with the highest id.
- **Read whole or not at all.** A latest record that cannot be read whole confirms
  nothing and names no clone, and no earlier one takes its place: `latest` raises
  `Unreadable`.
- **Written whole.** Each write replaces the file, so a reader meets the old one or the
  new one. A run's folder with no record in it is one that never began, since nothing of a
  run starts before its record is kept, and no reader counts it.
- **Alive** while the clone it names exists. `live` removes each record past that, and
  `forget` a clone's records with the clone, on the word of the caller that brought its
  commits back.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import secrets
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit.agent_confinement import CLEAN, RUN_FOLDER, Refused, remove_tree
from project_kit.kept_clone_check import Baseline

#: The folder of every record, in the run root. Its name does not start as a run's folder
#: does, so no sweep of stale runs reaches it.
RECORDS = "records"
RECORD_FILE = "record.json"
RECORD_VERSION = 1

#: The Task as the caller names it: one plain name, so it is a folder's and no path.
TASK = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
#: A run's id: the nanoseconds since the epoch, so the ids order, and a random part.
RUN_ID = re.compile(r"[0-9]{20}-[0-9a-f]{16}")

_COMMIT = re.compile(r"[0-9a-f]{40}")


class Unreadable(Exception):
    """The latest record cannot be read whole, and why."""


@dataclass(frozen=True)
class Record:
    """One run, as its record keeps it. `caller` is the process that asked for the run, by
    the name the backbone gave it, None where it could give none. `verdict` and `head`
    are the run's own check's, None until it ran. `built` is the commit the run ended
    built at, kept only on its caller's word, and `last_word` whether that caller said it
    writes and posts nothing more."""

    run_id: str
    caller_clone: str
    task: str
    clone: str
    branch: str
    commit: str
    default_head: str
    agent: str
    rules_of: str
    hosts: tuple[str, ...]
    tracker_host: str
    baseline: Baseline
    caller: str | None = None
    session_id: str | None = None
    verdict: str | None = None
    head: str | None = None
    built: str | None = None
    last_word: bool = False

    def as_json(self) -> dict[str, Any]:
        fields = {
            each.name: getattr(self, each.name)
            for each in dataclasses.fields(self)
            if each.name != "baseline"
        }
        return {
            "schema_version": RECORD_VERSION,
            **fields,
            "hosts": list(self.hosts),
            "baseline": self.baseline.as_json(),
        }


def key(caller_clone: Path) -> str:
    """The folder name of a caller's clone: a digest of its real path."""
    return hashlib.sha256(os.fsencode(caller_clone.resolve())).hexdigest()


def task_folder(root: Path, caller_clone: Path, task: str) -> Path:
    """The folder of the Task's records in the caller's clone. Raises `Refused` for a Task
    that is no plain name."""
    if not TASK.fullmatch(task):
        raise Refused(
            f"the Task {task!r} is no plain name: letters, digits, '.', '_' and '-', at most 64"
        )
    return root / RECORDS / key(caller_clone) / task


def new_folder(root: Path, caller_clone: Path, task: str) -> Path:
    """A fresh record folder, named by a new run's id, which comes after every other of the
    Task's, whatever the clock did. Only this user can use it."""
    folder = task_folder(root, caller_clone, task)
    last = max((int(name.partition("-")[0]) for name in _folders(folder)), default=0)
    made = folder / f"{max(time.time_ns(), last + 1):020d}-{secrets.token_hex(8)}"
    try:
        for part in (*reversed(folder.relative_to(root).parents[:-1]), folder.relative_to(root)):
            (root / part).mkdir(mode=0o700, exist_ok=True)
        made.mkdir(mode=0o700)
    except OSError as exc:
        raise Refused(
            f"the run's record cannot be made in {folder}: {exc.strerror or exc}",
            cause=RUN_FOLDER,
        ) from exc
    return made


def folder_of(root: Path, record: Record) -> Path:
    """The folder `record` lies in."""
    return task_folder(root, Path(record.caller_clone), record.task) / record.run_id


def keep(root: Path, record: Record) -> None:
    """Write `record` in its folder, whole, in place of the one there. Raises `OSError`."""
    target = folder_of(root, record) / RECORD_FILE
    written = target.with_suffix(".new")
    with written.open("w", encoding="utf-8") as stream:
        json.dump(record.as_json(), stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    written.replace(target)


def latest(root: Path, caller_clone: Path, task: str) -> Record | None:
    """The latest record of the Task in the caller's clone, or None where there is none.
    Raises `Unreadable` where it cannot be read whole."""
    records = _run_ids(task_folder(root, caller_clone, task))
    return _read(root, caller_clone, task, max(records)) if records else None


def live(root: Path, caller_clone: Path, task: str) -> tuple[list[Record], list[str]]:
    """Every record of the Task in the caller's clone, the latest first, and why each other
    one cannot be read. A record whose clone is gone is removed, and is not among them."""
    found: list[Record] = []
    unread: list[str] = []
    for run_id in sorted(_run_ids(task_folder(root, caller_clone, task)), reverse=True):
        try:
            record = _read(root, caller_clone, task, run_id)
        except Unreadable as exc:
            unread.append(str(exc))
            continue
        if os.path.lexists(record.clone):
            found.append(record)
        else:
            remove_tree(folder_of(root, record))
    return found, unread


def forget(root: Path, record: Record) -> None:
    """Remove every record of the Task that names the clone `record` names."""
    for each in live(root, Path(record.caller_clone), record.task)[0]:
        if each.clone == record.clone:
            remove_tree(folder_of(root, each))


def _run_ids(folder: Path) -> list[str]:
    """The ids of the runs `folder` holds a record of."""
    return [name for name in _folders(folder) if os.path.lexists(folder / name / RECORD_FILE)]


def _folders(folder: Path) -> list[str]:
    """The names of the run folders in `folder`, one with no record among them."""
    try:
        with os.scandir(folder) as listing:
            return [
                entry.name
                for entry in listing
                if RUN_ID.fullmatch(entry.name) and entry.is_dir(follow_symlinks=False)
            ]
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise Unreadable(f"the records in {folder} cannot be listed: {exc}") from exc


def _read(root: Path, caller_clone: Path, task: str, run_id: str) -> Record:
    """The record of one run, whole. Raises `Unreadable`."""
    path = task_folder(root, caller_clone, task) / run_id / RECORD_FILE
    try:
        document: Any = json.loads(path.read_text(encoding="utf-8"))
        record = _parsed(document)
    except (OSError, ValueError) as exc:
        raise Unreadable(f"the record of the run {run_id} cannot be read whole: {exc}") from exc
    named = (record.run_id, record.caller_clone, record.task)
    if named != (run_id, str(caller_clone.resolve()), task):
        raise Unreadable(f"the record of the run {run_id} names another run")
    return record


def _parsed(document: object) -> Record:
    """A record from its document. Raises `ValueError` for anything but a whole one."""
    if not isinstance(document, Mapping):
        raise ValueError("it is no object")
    fields = dict(cast("Mapping[str, Any]", document))
    if fields.pop("schema_version", None) != RECORD_VERSION:
        raise ValueError(f"it is not of version {RECORD_VERSION}")
    names = {each.name for each in dataclasses.fields(Record)}
    if set(fields) != names:
        raise ValueError(f"its fields differ: {', '.join(sorted(set(fields) ^ names))}")
    hosts = fields.pop("hosts")
    baseline = Baseline.from_json(fields.pop("baseline"))
    last_word = fields.pop("last_word")
    if not isinstance(hosts, list) or not isinstance(last_word, bool):
        raise ValueError("its hosts or its last word are of another kind")
    optional = {"caller", "session_id", "verdict", "head", "built"}
    texts = [*cast("list[object]", hosts)]
    texts += [value for name, value in fields.items() if name not in optional or value is not None]
    if not all(isinstance(text, str) for text in texts):
        raise ValueError("a field of it is no text")
    commits = [fields["commit"], fields["default_head"], fields["head"], fields["built"]]
    if not all(commit is None or _COMMIT.fullmatch(commit) for commit in commits):
        raise ValueError("a commit it names is no commit id")
    if fields["built"] is not None and (fields["built"], CLEAN) != (
        fields["head"],
        fields["verdict"],
    ):
        raise ValueError("it keeps a commit as built that the run's check did not bear out")
    return Record(
        hosts=tuple(cast("list[str]", hosts)), baseline=baseline, last_word=last_word, **fields
    )
