"""Which kinds of removal are on for a project, as its default branch says (COR-078
point 3; COR-084 point 2; ADR-121 point 8; ADR-127 point 1).

`cleanup.standing-consents` holds one entry for each kind, `true` or `false`, read at the
tip of the default branch on the shared remote by the strict reading (COR-054 point 5),
never from a working tree.

- **Absent means yes** for a kind that first saves the uncommitted work it removes, the
  two of worktrees, once that branch records a version of the methodology that holds
  COR-084. Which version that is no release says ahead, so the branch's own copy of the
  accepted record tells it: each version ships the records it holds. Such a yes covers
  only the worktrees inside the project's folder.
- **`true`** covers a kind's worktrees wherever they lie, and is the only yes for the
  kind that deletes for good, old workspace entries.
- **A fault is no consent to any kind:** a removal never rests on a guess.
- **The size limit that removes** is read with them, at the same tip (COR-084 point 3). One
  that does not read leaves the kinds on, and lets nothing go by size.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit import default_branch as db
from project_kit import friction_discovery as fd
from project_kit import space_limit
from project_kit import workspace_usage as usage
from project_kit.document_parts import parse_front_matter
from project_kit.friction_git import CommitTree
from project_kit.project_config import PROJECT_CONFIG_RELPATH, read_config

#: The kinds of removal, as their entries are named.
FINISHED = "finished-worktrees"
UNTOUCHED = "untouched-worktrees"
OLD = "old-workspace-entries"
KINDS = (FINISHED, UNTOUCHED, OLD)

#: The kinds an absent entry turns on: each saves uncommitted work first.
ON_WHERE_ABSENT = (FINISHED, UNTOUCHED)

#: Where a version keeps the record that turns them on, whatever its title's slug.
_RECORD = ".pkit/decisions/core/COR-084-"
_MANIFEST = ".pkit/manifest.yaml"


@dataclass(frozen=True)
class Consents:
    """The kinds that are on: `kinds`, and among them `given`, those an entry says `true`
    for; the commit read; why none is on where the reading failed; and `limit`, the size
    limit past which they remove sooner, or why it does not read."""

    kinds: frozenset[str]
    commit: str | None
    problem: str | None
    given: frozenset[str] = frozenset()
    limit: space_limit.SpaceLimit | str = "the default branch was not read"

    def reaching(self, kinds: frozenset[str], *, inside: bool) -> frozenset[str]:
        """Those of `kinds` that reach a worktree: each where it lies `inside` the project's
        folder, and elsewhere only one an entry says `true` for (COR-084 point 2)."""
        return kinds if inside else kinds & self.given


def read_consents(root: Path) -> Consents:
    """The kinds that are on at the tip of the default branch's remote-tracking reference;
    any fault reads as none (COR-078 point 3)."""
    branch = db.resolve_strict(root)
    if branch.commit is None:
        return Consents(frozenset(), None, branch.problem or "the default branch does not resolve")
    with CommitTree(root, branch.commit) as tree:
        config, unread = fd.read_mapping_at(root, tree, PROJECT_CONFIG_RELPATH.as_posix())
        on_where_absent = ON_WHERE_ABSENT if _holds_the_record(tree) else ()
    if unread is not None:
        return Consents(frozenset(), branch.commit, f"the configuration at the tip {unread}")
    entries = _entries(config)
    if isinstance(entries, str):
        return Consents(frozenset(), branch.commit, entries)
    given = frozenset(kind for kind, value in entries.items() if value)
    absent = frozenset(kind for kind in on_where_absent if kind not in entries)
    limit = space_limit.declared(config)
    return Consents(given | absent, branch.commit, None, given, limit)


def _entries(config: Mapping[str, Any]) -> dict[str, bool] | str:
    """The entries `config` holds, or why they do not read."""
    node: object = config
    for name, said in (
        ("cleanup", "`cleanup`"),
        ("standing-consents", "`cleanup.standing-consents`"),
    ):
        block = cast(Mapping[str, object], node)
        if name not in block:
            return {}
        node = block[name]
        if not isinstance(node, Mapping):
            return f"{said} at the tip is not a mapping"
    found: dict[str, bool] = {}
    for kind, value in cast(Mapping[str, object], node).items():
        if kind not in KINDS:
            return f"{kind!r} names no kind the backbone defines"
        if not isinstance(value, bool):
            return f"{kind} is {value!r}, not true or false"
        found[kind] = value
    return found


def _holds_the_record(tree: CommitTree) -> bool:
    """Whether the version of the methodology `tree` holds has COR-084, accepted."""
    for path in tree.files():
        if path.startswith(_RECORD):
            text, _ = fd.read_text_at(tree, path)
            front_matter = parse_front_matter(text)[0] if text is not None else None
            return front_matter is not None and front_matter.get("status") == "accepted"
    return False


# ---- what an upgrade says (COR-084 point 5) ------------------------------------------------


def upgrade_note(root: Path) -> list[str]:
    """What an absent entry means from the version that brings COR-084 on, for the report
    of the upgrade that brings it; nothing where the project's entries say yes or no to
    each kind it turns on.

    The upgrade brings it where the project's last commit records a version without it. So
    an upgrade run again after an interruption still says it, and one in a project that
    commits none of the methodology, where no kind is ever on, never does."""
    head = usage.git(root, "rev-parse", "--verify", "--quiet", "HEAD^{commit}").stdout.strip()
    if not head:
        return []
    with CommitTree(root, head) as tree:
        if tree.entry(_MANIFEST) is None or _holds_the_record(tree):
            return []
    entries = _entries(read_config(root))
    if isinstance(entries, str):
        return []
    absent = [kind for kind in ON_WHERE_ABSENT if kind not in entries]
    if not absent:
        return []
    return [
        "The clone's cleanup is now on where the project says nothing (COR-084). "
        f"`cleanup.standing-consents` has no entry for {' or '.join(absent)}, which means yes "
        "from the landing of this upgrade on, for the worktrees inside the project's folder. "
        "Uncommitted work is parked in git first, for 90 days. Past the size limit, "
        f"`cleanup.space-limit` ({space_limit.DEFAULT.written} where the project sets none), "
        "worktrees go sooner.",
        "The upgrade itself removes nothing and changes no setting. Each clone shows what a "
        "cleanup removes, and removes only after the next landing. To turn a kind off, set its "
        "entry to `false`.",
    ]
