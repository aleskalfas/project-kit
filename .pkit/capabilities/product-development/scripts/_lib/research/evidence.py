"""The evidence capability, as the research save reaches it (DEC-003 point 2; COR-030): whether the
project installed it, as its manifest records; its scope's lock, an exclusive `flock` on the folder
that holds the scope's `evidence.yaml`, which its add takes too; and its add, which writes records
into that file all or none, run as `pkit evidence add` by a caller that holds the lock already. The
shape of an evidence file and of a record is the evidence capability's, so nothing here reads more
of them than it needs."""

from __future__ import annotations

import fcntl
import json
import os
import tempfile
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from _lib import backbone
from _lib.common.reading import ReadError, as_list, as_mapping, read_yaml
from _lib.common.writes import Refused

#: The capability's name, as the manifest and `pkit` name it.
CAPABILITY = "evidence"

#: The methodology's record of the components a project installed.
MANIFEST = ".pkit/manifest.yaml"


def installed(root: Path) -> bool:
    """Whether the project at `root` installed the evidence capability, as its manifest records."""
    try:
        manifest = read_yaml(root / MANIFEST, MANIFEST)
    except ReadError:
        return False
    return any(
        as_mapping(entry).get("kind") == "capability"
        and as_mapping(entry).get("name") == CAPABILITY
        for entry in as_list(as_mapping(manifest).get("components"))
    )


@contextmanager
def scope_locked(folder: Path) -> Iterator[None]:
    """Hold the lock of the scope whose `evidence.yaml` lies in `folder`, for as long as the block
    runs."""
    handle = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield
    finally:
        os.close(handle)


def add(root: Path, folder: str, records: Sequence[Mapping[str, Any]]) -> None:
    """Write `records` into the evidence file of the scope `folder` lies in, through the evidence
    capability's add, in one call, all or none, under the lock the caller holds. A record the file
    holds already unchanged counts as written. Raises Refused with what the add said where it
    refuses."""
    if not records:
        return
    with tempfile.TemporaryFile("w+", encoding="utf-8") as given:
        json.dump(list(records), given, ensure_ascii=False, default=str)
        given.seek(0)
        done = backbone.run(
            ["pkit", CAPABILITY, "add", str(root / folder), "--records", "--lock-held"],
            cwd=root,
            stdin=given,
            capture_output=True,
            text=True,
            check=False,
        )
    if done.returncode != 0:
        said = (str(done.stderr or "") or str(done.stdout or "")).strip()
        raise Refused(f"the evidence capability's add refused the records: {said}")
