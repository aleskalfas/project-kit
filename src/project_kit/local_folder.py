"""`.pkit-local/`: the one folder of a clone that holds what pkit makes there and no
commit keeps, the working trees of `pkit workspace add` among them (ADR-127 point 4).

It lies in the clone's main checkout, once for all its checkouts, and carries a
`.gitignore` of its own that ignores everything in it, itself included. So it needs no
line in a file the project owns, and leaves no trace in a commit. `pkit init` and
`pkit sync` make it, and `pkit workspace add` completes it where it is missing.

pkit writes there only where no other account can and git keeps none of it: a folder
that is a link, that git tracks any part of, or that another account can write is
refused, never adopted or mended (:func:`refused`).
"""

from __future__ import annotations

import os
import stat
from collections.abc import Callable
from pathlib import Path

from project_kit import workspace_usage as usage

LOCAL_DIR = ".pkit-local"
"""The folder's name, at the main checkout's root."""

TREES_DIR = "trees"
"""The folder inside it that holds the working trees pkit makes."""

IGNORE_FILE = ".gitignore"
IGNORE_TEXT = (
    "# What pkit makes in this clone and no commit keeps. pkit writes this file (ADR-127).\n*\n"
)


def main_checkout(root: Path, common: Path) -> Path | None:
    """The main checkout of the clone whose common git directory is `common`, read from
    `root`, one of its checkouts. None where there is none to find: around a bare
    repository, or from a linked tree of a clone whose git folder lies apart from its
    checkout."""
    own = usage.git(root, "rev-parse", "--path-format=absolute", "--git-dir")
    if own.returncode == 0 and Path(own.stdout.strip()).resolve() == common:
        return usage.checkout_of(root)
    bare = usage.git(common, "rev-parse", "--is-bare-repository")
    if common.name != ".git" or bare.stdout.strip() != "false":
        return None
    return common.parent


def trees(main: Path) -> Path:
    """Where the working trees pkit makes lie."""
    return main / LOCAL_DIR / TREES_DIR


def refused(main: Path) -> str | None:
    """Why pkit writes nothing in the folder of the checkout `main`, or None where it
    may, whether or not the folder is there yet."""
    folder = main / LOCAL_DIR
    for path, right_kind, kind in (
        (folder, stat.S_ISDIR, "folder"),
        (folder / TREES_DIR, stat.S_ISDIR, "folder"),
        (folder / IGNORE_FILE, stat.S_ISREG, "file"),
    ):
        why = _unsafe(path, right_kind, kind)
        if why is not None:
            return f"{path} {why}"
    if usage.common_dir(main) is None:
        return None
    tracked = usage.git(main, "ls-files", "--", LOCAL_DIR)
    if tracked.returncode != 0:
        return f"git cannot say whether it tracks {folder}: {tracked.stderr.strip()}"
    if tracked.stdout.strip():
        return (
            f"git tracks files in {folder}, which no commit may hold — take them out of the "
            f"index with `git rm -r --cached {LOCAL_DIR}`"
        )
    return None


def _unsafe(path: Path, right_kind: Callable[[int], bool], kind: str) -> str | None:
    """Why pkit may not write to the entry at `path`; None where it may, or where the
    entry is missing."""
    try:
        held = os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError as exc:
        return f"cannot be read: {exc.strerror or exc}"
    if stat.S_ISLNK(held.st_mode):
        return f"is a symlink, which may lead anywhere — remove it, so a {kind} can take its place"
    if not right_kind(held.st_mode):
        return f"is not a {kind} — move it aside"
    if held.st_uid != os.getuid():
        return "belongs to another account, which can write it — move it aside"
    if held.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        return "can be written by another account — take that away with `chmod go-w`"
    return None


def make(main: Path) -> bool:
    """Make what is missing of the folder in the checkout `main`, which `refused` lets
    pass, and put its `.gitignore` right. Whether anything changed. Raises `OSError`
    where it cannot be written.

    The modes are given, not left to the umask: one that lets a group write would make
    a folder `refused` then refuses."""
    changed = False
    for folder in (main / LOCAL_DIR, trees(main)):
        if not folder.is_dir():
            folder.mkdir(mode=0o700, exist_ok=True)
            changed = True
    ignore = main / LOCAL_DIR / IGNORE_FILE
    if not _ignores(ignore):
        scratch = ignore.with_name(f"{IGNORE_FILE}.{os.getpid()}.tmp")
        scratch.write_text(IGNORE_TEXT, encoding="utf-8")
        scratch.chmod(0o600)
        os.replace(scratch, ignore)
        changed = True
    return changed


def _ignores(ignore: Path) -> bool:
    try:
        return ignore.read_text(encoding="utf-8") == IGNORE_TEXT
    except (FileNotFoundError, UnicodeDecodeError):
        return False


def ensure(root: Path, *, dry_run: bool = False) -> list[tuple[str, str]]:
    """Make the folder for the project at `root`, as `pkit init` and `pkit sync` do.

    Returns `(verb, detail)` status lines for the caller to print. Idempotent. The
    folder lies once in the clone, in its main checkout, so from any other checkout,
    and around a bare repository, this makes none and says so. Outside a git repository
    it lies in the project all the same."""
    common = usage.common_dir(root)
    main = root if common is None else main_checkout(root, common)
    if main is None:
        return [("skipped", f"{LOCAL_DIR}/ — this clone has no main checkout to hold it")]
    if main.resolve() != root.resolve():
        return [("skipped", f"{LOCAL_DIR}/ — it lies in the clone's main checkout, {main}")]
    why = refused(root)
    if why is not None:
        return [("refused", why)]
    if dry_run:
        whole = trees(root).is_dir() and _ignores(root / LOCAL_DIR / IGNORE_FILE)
        return [("unchanged" if whole else "would create", f"{LOCAL_DIR}/")]
    return [("created" if make(root) else "unchanged", f"{LOCAL_DIR}/")]
