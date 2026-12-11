"""The change's base, as `review-pr` names it in each reviewer's brief
(project-management DEC-098 point 1).

A change's base is the merge base of its head and its base branch: the newest commit
of the base branch that the head holds. `review-pr` reads the pull request's head and
its base branch's head from the code host (DEC-028), so it takes their merge base
from the code host too, which holds both commits where this clone may hold neither.
pm computes no merge base of its own (COR-054 point 5).

- `read` asks the code host for the merge base of the head reviewed and the base
  branch's head the command read, or says why it could not.
- `brief` is what a reviewer's brief says of it: the commit, the two commits it is
  the merge base of, and that a judged block judges the change against a document
  as it stands there (DEC-091 point 1). Where the code host gave none, it names the
  two commits and how to take their merge base.

The verdict's marker keeps the base branch's head, never this commit: by that head
a verdict finds its base retargeted or rewritten (DEC-028).
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

#: A full commit id, as the code host gives one.
COMMIT_ID = re.compile(r"[0-9a-f]{40}")

#: How a pm command calls `gh`: `_lib.gh.gh_run`'s form.
Runner = Callable[..., subprocess.CompletedProcess[str]]


@dataclass(frozen=True)
class BaseRead:
    """The change's base, `commit`, the merge base of the head reviewed and `tip`, the
    base branch's head the command read. Where it could not be read, `commit` is ""
    and `problem` says why."""

    tip: str
    commit: str = ""
    problem: str = ""


def read(head: str, tip: str, config: dict[str, Any], *, run: Runner) -> BaseRead:
    """The merge base of commit `head` and commit `tip`, the base branch's head, as
    the code host compares them through `run`; or why it could not be read."""
    if not COMMIT_ID.fullmatch(head) or not COMMIT_ID.fullmatch(tip):
        return BaseRead(tip, problem="the PR's head or its base branch's head is no commit id")
    argv = [
        "gh",
        "api",
        f"repos/{{owner}}/{{repo}}/compare/{tip}...{head}?per_page=1",
        "--jq",
        ".merge_base_commit.sha",
    ]
    try:
        proc = run(argv, config, check=False)
    except FileNotFoundError:
        return BaseRead(tip, problem="`gh` not on PATH")
    if proc.returncode != 0:
        said = (proc.stderr or "").strip().splitlines()
        return BaseRead(tip, problem=said[-1] if said else f"gh exited {proc.returncode}")
    commit = (proc.stdout or "").strip()
    if not COMMIT_ID.fullmatch(commit):
        return BaseRead(tip, problem="the code host's answer names no commit")
    return BaseRead(tip, commit=commit)


def brief(found: BaseRead | None, head: str, branch: str | None) -> str:
    """What a reviewer's brief says of the change's base, beside `head`, the head it
    reviews, against the branch `branch`; nothing where no base was read for a head."""
    if found is None or not head:
        return ""
    tip = f"`{branch}`'s head {found.tip}" if branch else f"the base branch's head {found.tip}"
    if found.commit:
        return (
            f"The change's base is commit {found.commit}, the merge base of that head and "
            f"{tip}, which this review read. A judged block judges the change against a "
            "document as it stands at that commit: read the document there, as `git show "
            f"{found.commit}:<path>` reads one. "
        )
    return (
        f"The change's base, the merge base of that head and {tip}, which this review "
        f"read, could not be read from the code host: take it with `git merge-base {head} "
        f"{found.tip}`. A judged block judges the change against a document as it stands "
        "at that commit: read the document there. "
    )
