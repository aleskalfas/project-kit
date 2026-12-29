#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""software-engineering capability — pages: the pages of good practice and the project's
conventions an agent reads for a change, as the change's base holds them (ADR-116;
[software-engineering:DEC-013-pages-by-kind-of-software]).

One answer for every reader. It joins the list of pages, `pkit::good-practice:pages`, with the
kinds of software the project declares, `pkit::good-practice:kinds`, and names, for each path
given, the pages that bind on it. A path need not exist. Both points are resolved in a copy of
the commit, written in the command's own folder of the agent workspace and removed when it
ends (`_lib.workspace`).

A query: read-only and offline. It fetches nothing, so a reader that gives a base branch
fetches it first. Its environment is uv's, which `pkit init`, `sync`, `capabilities install`
and `upgrade` prepare, so it needs `uv` on PATH.

Usage:
  pkit software-engineering pages --commit <commit> [<path>...]
  pkit software-engineering pages --head <commit> --base <branch> [<path>...]

  --agent <name>   the conventions as the agents' overlay names them for that agent
  --json           the answer as one document, whose form the capability's README states

Exit codes:
  0  resolved
  1  unresolved: the answer says why, and the fix
  2  usage error
"""

from __future__ import annotations

import argparse
import json
import posixpath
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from _lib import change, conventions, practice_source
from _lib.commit_tree import CommitTree, Unresolved
from _lib.practice_answer import Answer, Asked
from _lib.workspace import Workspace


def main() -> int:
    args = _arguments()
    asked = Asked(None, tuple(args.paths), args.head, args.base)
    try:
        root = change.repository_root(Path.cwd())
        commit = _commit(root, args)
        asked = Asked(commit, asked.paths, asked.head, asked.base)
        answer = _answer(root, commit, asked, args.agent)
    except change.BaseUnreadable as exc:
        fix = "fetch the commit and the base branch into this clone, then ask again"
        answer = Answer(asked, unresolved=Unresolved(str(exc), fix))
    except Unresolved as exc:
        answer = Answer(asked, unresolved=exc)
    if args.json:
        print(json.dumps(answer.document(), indent=2, ensure_ascii=False))
    else:
        print(answer.text())
    return 0 if answer.unresolved is None else 1


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering pages",
        description=(
            "Answer which pages of good practice, and which of the project's conventions, an "
            "agent reads for a change, as the change's base holds them (ADR-116). Read-only "
            "and offline."
        ),
    )
    parser.add_argument("--commit", help="The commit to answer at, such as the change's base.")
    parser.add_argument("--head", help="The change's head: the answer is at its base.")
    parser.add_argument("--base", metavar="BRANCH", help="The change's base branch, with --head.")
    parser.add_argument("--agent", help="The agent whose conventions the overlay is asked for.")
    parser.add_argument("--json", action="store_true", help="Print the answer as one document.")
    parser.add_argument(
        "paths", nargs="*", type=_path, metavar="PATH", help="A path from the repository's root."
    )
    args = parser.parse_args()
    if (args.commit is None) == (args.head is None) or (args.head is None) != (args.base is None):
        parser.error("give --commit alone, or --head with --base")
    return args


def _path(given: str) -> str:
    """A path as git names it, from the repository's root."""
    path = posixpath.normpath(given)
    if path == ".." or path.startswith(("/", "../")):
        raise argparse.ArgumentTypeError(f"{given!r} is no path from the repository's root")
    return path


def _commit(root: Path, args: argparse.Namespace) -> str:
    """The commit to answer at: the one given, or the merge base of the head and its base
    branch, as the backbone reads it from this clone."""
    if args.commit is not None:
        return _named(root, args.commit)
    head = _named(root, args.head)
    base = change.read_base(args.base, head=head)
    if base.fork is None:
        raise change.BaseUnreadable(f"{args.head} shares no history with {args.base}")
    return base.fork


def _named(root: Path, revision: str) -> str:
    """The full id of the commit `revision` names in this clone."""
    commit = change.resolve_head(root, revision).commit
    if commit is None:
        raise change.BaseUnreadable(f"{revision!r} names no commit here")
    return commit


def _answer(root: Path, commit: str, asked: Asked, agent: str | None) -> Answer:
    files = change.files_at_head(root, change.Head(commit))
    with Workspace(root, "pages-runs") as workspace:
        tree = CommitTree(root, commit, workspace.copy_of(root, commit, "commit"), files)
        practice = practice_source.read(tree, asked.paths)
        return Answer(asked, practice, conventions.read(root, tree, agent))


if __name__ == "__main__":
    sys.exit(main())
