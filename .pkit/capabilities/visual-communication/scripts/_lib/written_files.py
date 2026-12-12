"""The files of written code as they lie: a file read as its writer wrote it, and the folder a
code writer writes beside its file (visual-communication DEC-002 point 1, DEC-006 points 5
and 8, DEC-091 point 6).

- **A file read as written** (`as_written`): the CRLF line endings a checkout may give it
  read as LF, by the check and by a run alike.
- **The folder beside the file.** A writer whose declaration names `folder`, the ending of
  its file's name, writes its other files in a folder beside that file, named as the file
  without that ending: `design/brand.resolver.json` beside `design/brand/` (`folder_of`).
  The folder lies only where the file may lie, so it is refused reached through a link, or
  where a file lies at its place (`out_problem`). It holds the writer's files alone.
- **The record names them.** The record beside the file names each file of the folder with
  its hash as written, under `files`, by its path within the folder (`FILES`).
- **What a run refuses** (`refusal`): a file in the folder the record does not name; a file
  the record names that was edited since it was written; and, where the record is missing,
  any file in the folder. Each names the path. A file the brand no longer gives, the record
  naming it and its hash matching, the run removes.
- **What the check finds** (`findings`): a file in the folder the record does not name
  fails, as written code with no record does; a file the record names that is missing, or
  that differs from its hash, fails as the code missing or edited does.

Knows nothing of the brand, the writer or the declaration's other fields.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib.findings import FAILS, Finding
from _lib.reading import sha256

#: The field of the record beside the code that names each file of the writer's folder,
#: by its path within the folder, with its hash as written.
FILES = "files"


def as_written(code: Path) -> bytes:
    """The code's bytes as the writer wrote them: the CRLF line endings a checkout may give
    it read as LF. The check and a run compare the code so."""
    return code.read_bytes().replace(b"\r\n", b"\n")


def folder_of(out: str, ending: str) -> str:
    """The folder beside the file `out`, which ends in `ending`, relative to the project
    root: `out` without that ending."""
    return out[: -len(ending)]


def out_problem(root: Path, out: str, ending: str) -> str | None:
    """Why a writer whose file's name ends in `ending` cannot write `out`, a path relative
    to the project root that may hold a file, and its folder beside it; or None."""
    folder = folder_of(out, ending) if out.endswith(ending) else ""
    if not folder or folder.endswith("/"):
        return f"does not end in `{ending}` after a name, as the writer's file does"
    target = root / folder
    for path in (target, *target.parents):
        if path == root:
            break
        if path.is_symlink():
            link = path.relative_to(root).as_posix()
            return f"has its folder {folder} reached through the link {link}"
    if target.exists() and not target.is_dir():
        return f"has its folder {folder} where a file lies"
    return None


def listed(root: Path, folder: str) -> list[str]:
    """Each file in the folder `folder`, relative to the project root, by its path within
    it, in name order; a link counts as a file, and none is followed."""
    top = root / folder
    if not top.is_dir() or top.is_symlink():
        return []
    found = []
    pending = [top]
    while pending:
        for path in pending.pop().iterdir():
            if path.is_dir() and not path.is_symlink():
                pending.append(path)
            else:
                found.append(path.relative_to(top).as_posix())
    return sorted(found)


def recorded(record: Mapping[str, Any]) -> dict[str, str] | None:
    """The files a record names in the writer's folder, each with its hash, or None where it
    names none in that shape."""
    held = record.get(FILES)
    if not isinstance(held, Mapping) or not all(
        isinstance(path, str) and isinstance(digest, str) for path, digest in held.items()
    ):
        return None
    return dict(held)


def hashes(files: Mapping[str, bytes]) -> dict[str, str]:
    """The hash of each file of `files`, by its path within the folder, in name order."""
    return {path: sha256(files[path]) for path in sorted(files)}


def up_to_date(
    root: Path, folder: str, kept: Mapping[str, str] | None, files: Mapping[str, bytes]
) -> bool:
    """Whether the record names exactly `files` with their hashes, and the folder holds each,
    read as written, and nothing else."""
    if kept != hashes(files):
        return False
    if listed(root, folder) != sorted(files):
        return False
    return all(as_written(root / folder / path) == data for path, data in files.items())


def refusal(root: Path, folder: str, kept: Mapping[str, str] | None, record: str) -> str | None:
    """Why a run may not write the folder `folder`, whose record, `record`, names `kept`, or
    None where the record is missing or names no files: each naming the path."""
    lying = listed(root, folder)
    if kept is None:
        if lying:
            return (
                f"{folder}/{lying[0]} lies in the writer's folder, and no record {record} names "
                f"what the writer wrote there: move the folder's files away, then write again"
            )
        return None
    for path in lying:
        if path not in kept:
            return (
                f"{folder}/{path} lies in the writer's folder, and its record {record} does not "
                f"name it: the folder holds the writer's files alone, so move it out"
            )
    for path, digest in kept.items():
        file = root / folder / path
        if file.is_file() and sha256(as_written(file)) != digest:
            return (
                f"{folder}/{path} was edited since the writer wrote it: take the edit back, or "
                f"remove the file, and change the brand or the declaration instead"
            )
    return None


def findings(
    root: Path, folder: str, kept: Mapping[str, str], record: str, fix: str
) -> list[Finding]:
    """What the check finds in the folder `folder`, whose record, `record`, names `kept`:
    each file it does not name, and each it names that is missing or edited."""
    found = [
        Finding(
            "code-file-unrecorded",
            FAILS,
            f"{folder}/{path} lies in the folder of written code, and its record {record} does "
            f"not name it: the folder holds the writer's files alone",
            file=f"{folder}/{path}",
            fix=f"move the file out of {folder}",
        )
        for path in listed(root, folder)
        if path not in kept
    ]
    for path, digest in kept.items():
        file = root / folder / path
        if not file.is_file():
            found.append(
                Finding(
                    "code-missing",
                    FAILS,
                    f"the record {record} names {folder}/{path}, which is missing",
                    file=record,
                    fix=fix,
                )
            )
        elif sha256(as_written(file)) != digest:
            found.append(
                Finding(
                    "code-edited",
                    FAILS,
                    f"{folder}/{path} is not the code its record says was written: it was "
                    f"edited, or written by something else",
                    file=f"{folder}/{path}",
                    fix=f"remove the file, or take the edit back, then {fix}; change the brand "
                    f"or the declaration instead",
                )
            )
    return found
