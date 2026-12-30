"""How a point is found, and where a change originates (COR-050 points 3, 4, 5 and 9).

Both friction checks read an artefact's history through this module: the
whole-repository check from HEAD, the change check from its base, where a
change alters an artefact's `at` or brings back a deferral (point 6).

**The one log** (`read_history`). One `git log --raw -M -c` from a commit
lists every commit with the paths it touched — a merge commit with the paths
it changed against every parent, git's combined diff, so what a merge wrote
itself is read like any other commit — and, for each path, the file's mode
and object after the commit and at each parent (`DiffEntry.after`,
`DiffEntry.before`). Everything else is matched in memory: which commits a
point reaches (`History.ancestors`), which commits touched a path
(`History.touched`), a file's names over time (`History.versions`, renames
followed as git's rename detection paired them).

**The commits on the first-parent line** (point 7; `first_parent_changes`). The
newest commits on the line of first parents from the newest commit, each with
the paths it changed against its first parent: what the warning on an
over-broad anchor counts its flags in (ADR-080 point 2). A commit with one
parent is read from the one log; a merge, against its first parent, from one
`git diff-tree` for them all. A line that ends at a shallow clone's cut,
short of the count asked for, is told apart from one that ends at the root
(`cut_short`): the clone lacks history that exists.

**The revalidation point** (point 3; `Walker.carried`). An artefact's history
is its file's, renames followed, back to where the file was last added — for
a collection entry, back to where the entry was last added to its file. A
*write* of a value is a version that carries it where no parent of its commit
did; the points are the writes no other write is an ancestor of: where the
artefact *first* carried the value. A commit that writes back a value the
artefact carried before — the revert of a revalidation — is a write, and an
earlier write is its ancestor, so it is never a point. Writes on lines of work
that do not descend from one another — a revalidation cherry-picked onto
another line — are each a point. Which came first is read from ancestry,
never from timestamps or the log's date order. Without `at`, the marker is the
block itself.

**Where an artefact starts** (point 3; `Walker.added`). The newest version of its
file that holds it where no parent's file does: for a document, where its file was
last added, and for a collection entry, where the entry was last added to its file.
The answer reader reads no answer and no point from before it (`answer_files`,
COR-062 point 6), so an entry removed and added back starts its answers again.

**The deferral point** (point 4; `Walker.deferral_point`). The newest version
that introduced the entry on the anchor — present there, absent at every
parent — unless that introduction puts back an entry the artefact carried
before, with the same anchor and reason (whitespace folded): then it keeps
the point of the entry it puts back, the introduction of the stretch that
held it, tested again the same way. Rewording within a stretch moves nothing.

**Reading little** (critic G4). A file's versions are parsed once each, by
object id, shared by every artefact in the file; and a version whose bytes
hold none of what the walk looks for — the value, in any spelling YAML's
timestamp grammar allows (`stamps_in`), sought in its front matter alone,
where every artefact's data is read; the block's key; every word of a
deferral's reason (`reason_words`), sought in its front matter alone too,
where it writes no backslash — carries none of it, so it is never parsed.
The walk that finds where each entry of a collection file was last added
reads each version of the file from git once, however many of its entries
it seeks: it keeps their bytes by object id while it walks that file, and
lets them go when it walks another, so it holds one file's versions at most
(`Walker.added`). So does the walk to a deferral's point, however many
deferrals of the file it walks for, keeping each version's front matter
alone (`Walker.deferral_point`).

**A shallow clone.** The boundary commit is listed as adding every file. A
value — or a deferral entry — the file already carries there has its point
beyond the clone: *unreachable*. Otherwise a value first carried inside the
clone is taken as first carried there, and the reading says the clone was
*cut* (`Carried.cut`).

**When an anchor has changed** (points 3 to 5; `changed_since`). With several
answering states, an anchor has changed only where what it stands on differs,
as a whole, from what it stood on at every one of them: both checks judge an
anchor by that one rule.

**Where a change originates** (point 9; `line_changes`, `origin`). Each part
of an anchor is measured from one answering state at a time, along the
lines that carry it from that state to HEAD: from HEAD, each commit leads to
the parents holding the part as it does — a commit that changed it, to all
of them — so an edit a merge discarded by taking the part whole from another
parent is on no line. The changes on them are the commits whose part
differs from it at every parent, and each merge descending from the state
that took the part whole from one side where what it took came down from
the state's history unchanged and differs from the part there — it brought
back what the part was before the state, and git's combined diff, listing
only what differs from every parent, does not list it. A part that differs
always has a change: where the lines end outside the state's history and
none is found, it is the newest merge on them that took the part whole,
else the state itself. Of the changes, those that leave the part as it
stood at the state put it back; the origin is the oldest of the others that
no put-back descends from — so an edit put back and made again is dated
from the second edit — else the newest. An anchor's debt is dated where it
came to differ from every answering state: of each state's oldest origin,
the newest. Where no merge lies between the state and HEAD, the commits
between are one line, and the changes are read from the log alone;
otherwise a merge's parents are read from their trees.
"""

from __future__ import annotations

import bisect
import functools
import heapq
import re
from collections import Counter, OrderedDict
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, TypeVar

from project_kit.document_parts import split_front_matter
from project_kit.friction_discovery import (
    Anchor,
    Artefact,
    ArtefactKind,
    SetAside,
    entry_reason,
    parse_artefacts,
    parsed_at,
)
from project_kit.friction_git import (
    LINK_MODE,
    SHORT,
    BlobReader,
    DiffEntry,
    TreeEntry,
    parse_name_status,
    run_git,
    tree_entry,
)

# A record of the log starts with this byte; the fields inside are NUL-separated.
_RECORD_START = "\x01"
_LOG_FORMAT = f"--format={_RECORD_START}%H%x00%P%x00%an%x00%aI%x00%s"

# The mode of a submodule in a git tree: a commit, never a file to read.
_GITLINK_MODE = "160000"

# A time as YAML's timestamp grammar writes one — the grammar the front-matter reader
# resolves an unquoted `at` by; a quoted one validates only as `YYYY-MM-DDTHH:MM:SSZ`,
# which it reads too: the date, then `T`, `t` or whitespace — a line break inside a
# plain scalar included — then the time, month, day and hour with one digit or two; an
# optional fraction; an optional zone, `Z` or an offset. Its groups are the fields. The
# year is four `\d`s written out, not `\d{4}`: the same match, but a pattern that opens
# on a digit class lets the engine skip to the next digit rather than try every byte,
# which halves the time a scan of a history's blobs takes.
_STAMP = re.compile(
    rb"(\d\d\d\d)-(\d\d?)-(\d\d?)(?:[Tt]|\s+)(\d\d?):(\d\d):(\d\d)(?:\.\d*)?"
    rb"(?:\s*(?:Z|([-+])(\d\d?)(?::?(\d\d))?))?"
)

# How `stamp` writes an instant.
_INSTANT = "%Y-%m-%dT%H:%M:%S"

# The bytes every version carrying a `friction` block holds.
_BLOCK_KEY = b"friction"

# How many blobs the walker keeps in memory between a prefilter and a parse, beside
# what it keeps for the walk of one file (`Walker._kept`, `Walker._kept_data`).
_RECENT = 16

# The shortest word of a deferral's reason worth searching for.
_SHORTEST_WORD = 4


# --- the history, from one log -----------------------------------------------


@dataclass(frozen=True)
class Commit:
    """One commit of the history: what git says about it, and the paths it touched."""

    sha: str
    parents: tuple[str, ...]
    author: str
    date: datetime  # the author date
    subject: str
    entries: tuple[DiffEntry, ...]

    def as_json(self) -> dict[str, Any]:
        return {
            "commit": self.sha,
            "author": self.author,
            "date": self.date.isoformat(),
            "change": self.subject,
        }

    @property
    def short(self) -> str:
        return self.sha[:SHORT]

    @property
    def day(self) -> str:
        return self.date.astimezone(UTC).date().isoformat()


@dataclass(frozen=True)
class MergeEntry(DiffEntry):
    """A path a merge commit changed against every parent, as git's combined diff lists it.

    What the merge wrote itself — resolving a conflict, or revalidating while
    merging — never what it took from one side, which that side's commits
    carry. `sources` is the file's name at each parent, in parent order;
    `None` where that parent has no such file. The status reads as a single
    commit's would: `A` when no parent has the file, `D` when the merge
    removed it, `R` from `old_path` when every parent has it under that one
    other name, `M` otherwise.
    """

    sources: tuple[str | None, ...] = ()


@dataclass(frozen=True)
class Version:
    """One state of a file in its history: the commit that produced it and the file's name then."""

    index: int  # the commit's position in the log: 0 is the newest
    path: str
    entry: DiffEntry

    @property
    def sources(self) -> tuple[str | None, ...]:
        """The file's name at each parent of the commit, in parent order; `None` where none."""
        entry = self.entry
        if isinstance(entry, MergeEntry):
            return entry.sources
        if entry.status == "A":
            return (None,)
        if entry.status == "R" and entry.old_path is not None:
            return (entry.old_path,)
        return (self.path,)

    def parents(self) -> Iterator[tuple[TreeEntry | None, str | None]]:
        """The file at each parent of the commit: its entry there and its name there."""
        before = self.entry.before or (None,) * len(self.sources)
        yield from zip(before, self.sources, strict=False)


class History:
    """Every commit reachable from one commit, newest first, matched in memory.

    The order is the log's `--date-order`: by commit date, but no parent
    before all of its children, so whatever a walk stops at, every descendant
    of it has been seen. Answers three questions without a further `git
    log`: which commits a point reaches (`ancestors`), which commits touched
    a path (`touched`), and what names a file had over time (`versions`,
    renames followed as git's rename detection paired them). A merge commit
    lists only the paths it changed against every parent (`MergeEntry`): what
    it took from one side, that side's commits carry. `shallow` names the
    commits at which a shallow clone's history is cut.
    """

    def __init__(self, commits: Sequence[Commit], shallow: frozenset[str]) -> None:
        self.commits = tuple(commits)
        self.shallow = shallow
        self._index = {c.sha: i for i, c in enumerate(self.commits)}
        self._by_path: list[dict[str, DiffEntry]] = []
        self._moved_away: dict[tuple[int, str], DiffEntry] = {}
        self._touched: dict[str, list[int]] = {}
        for i, commit in enumerate(self.commits):
            by_path: dict[str, DiffEntry] = {}
            for entry in commit.entries:
                by_path.setdefault(entry.path, entry)
                self._touched.setdefault(entry.path, []).append(i)
                if entry.old_path is not None:
                    self._touched.setdefault(entry.old_path, []).append(i)
                    self._moved_away.setdefault((i, entry.old_path), entry)
            self._by_path.append(by_path)
        self.paths: tuple[str, ...] = tuple(sorted(self._touched))
        """Every path any commit touched, sorted."""
        self.merges: tuple[int, ...] = tuple(
            i for i, commit in enumerate(self.commits) if len(commit.parents) > 1
        )
        """The log index of every merge commit."""
        self._ancestors: dict[int, frozenset[int]] = {}
        self._descendants: dict[int, frozenset[int]] = {}
        self._merged: dict[tuple[int, int], bool] = {}
        self._names: dict[str, tuple[str, ...]] = {}

    @functools.cached_property
    def parent_positions(self) -> tuple[tuple[int | None, ...], ...]:
        """Each commit's parents by log index, in parent order; `None` for a parent this
        clone does not hold."""
        return tuple(tuple(map(self._index.get, commit.parents)) for commit in self.commits)

    @functools.cached_property
    def child_counts(self) -> tuple[int, ...]:
        """How many commits of this history name each commit as a parent."""
        counts = [0] * len(self.commits)
        for parents in self.parent_positions:
            for parent in parents:
                if parent is not None:
                    counts[parent] += 1
        return tuple(counts)

    @functools.cached_property
    def _listed_paths(self) -> tuple[frozenset[str], ...]:
        return tuple(
            frozenset(
                path
                for entry in commit.entries
                for path in (entry.path, entry.old_path)
                if path is not None
            )
            for commit in self.commits
        )

    def listed(self, index: int) -> frozenset[str]:
        """Every path the commit at `index` touched — either side of a rename."""
        return self._listed_paths[index]

    def position(self, sha: str) -> int | None:
        """The log index of the commit `sha`, or `None` when this history does not list it."""
        return self._index.get(sha)

    def touched(self, path: str) -> Sequence[int]:
        """The commits that touched `path`, newest first — either side of a rename counts."""
        return self._touched.get(path, ())

    def entry(self, index: int, path: str) -> DiffEntry | None:
        """What the commit at `index` did to the file at `path`, or `None` where it did nothing."""
        return self._by_path[index].get(path)

    def touching(self, index: int, path: str) -> DiffEntry | None:
        """What the commit at `index` did that touched `path`: its entry under `path`, else
        the rename that moved the file away from `path`; `None` where it did neither."""
        return self._by_path[index].get(path) or self._moved_away.get((index, path))

    def merged(self, earlier: int, later: int) -> bool:
        """Whether a merge commit lies among the commits `later` reaches and `earlier` does
        not: where none does, those commits are one line, each with one parent."""
        key = (earlier, later)
        found = self._merged.get(key)
        if found is None:
            covered, reached = self.ancestors(earlier), self.ancestors(later)
            found = any(i in reached and i not in covered for i in self.merges)
            self._merged[key] = found
        return found

    def ancestors(self, index: int) -> frozenset[int]:
        """The commits the commit at `index` reaches, itself included, within this clone."""
        found = self._ancestors.get(index)
        if found is not None:
            return found
        seen: set[int] = set()
        stack = [index]
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            known = self._ancestors.get(current)
            if known is not None:  # all it reaches, read for an earlier question
                seen |= known
                continue
            seen.add(current)
            stack.extend(p for p in self.parent_positions[current] if p is not None)
        found = frozenset(seen)
        self._ancestors[index] = found
        return found

    def descendants(self, index: int) -> frozenset[int]:
        """The commits that reach the commit at `index`, itself included — one pass back up
        the log from it, which lists every commit before its parents."""
        found = self._descendants.get(index)
        if found is None:
            seen = {index}
            for later in range(index - 1, -1, -1):
                if any(parent in seen for parent in self.parent_positions[later]):
                    seen.add(later)
            found = self._descendants[index] = frozenset(seen)
        return found

    def reached(self, points: Iterable[int]) -> frozenset[int]:
        """The commits any of `points` reaches, the points included."""
        listed = tuple(points)
        if len(listed) == 1:
            return self.ancestors(listed[0])
        found: frozenset[int] = frozenset()
        for point in listed:
            found = found | self.ancestors(point)
        return found

    def versions(self, path: str) -> Iterator[Version]:
        """The states of the file now at `path`, newest first, back to where it was added.

        A rename switches to the file's earlier name; a deletion carries no
        state and is skipped; an addition is the last state.
        """
        current = path
        start = 0
        while True:
            indices = self._touched.get(current, [])
            position = bisect.bisect_left(indices, start)
            entry: DiffEntry | None = None
            while position < len(indices):
                entry = self._by_path[indices[position]].get(current)
                if entry is not None:
                    break
                position += 1
            if entry is None:
                return
            index = indices[position]
            start = index + 1
            if entry.status == "D":
                continue
            yield Version(index, current, entry)
            if entry.status == "R" and entry.old_path is not None:
                current = entry.old_path
            elif entry.status == "A":
                return

    def names(self, path: str) -> tuple[str, ...]:
        """Every name the file now at `path` had, newest first, `path` itself first: walked
        once for each path, since the history does not change."""
        found = self._names.get(path)
        if found is None:
            names = dict.fromkeys([path])
            for version in self.versions(path):
                names.setdefault(version.path)
                names.update(dict.fromkeys(s for s in version.sources if s is not None))
            found = self._names[path] = tuple(names)
        return found

    def is_cut(self, index: int) -> bool:
        """Whether the commit at `index` is where a shallow clone's history stops."""
        return self.commits[index].sha in self.shallow

    def added(self, index: int, path: str) -> bool:
        """Whether the commit at `index` added the file at `path`: no parent of it held one."""
        entry = self._by_path[index].get(path)
        return entry is not None and entry.status == "A"

    def paths_after(self, reached: frozenset[int]) -> frozenset[str]:
        """Every path a commit outside `reached` touched — either side of a rename."""
        return frozenset(
            path
            for index, by_path in enumerate(self._by_path)
            if index not in reached
            for entry in by_path.values()
            for path in (entry.path, entry.old_path)
            if path is not None
        )


def read_history(root: Path, head: str) -> History:
    """`git log --raw -M -c` from `head`: one listing for the whole reading.

    `-c` lists a merge commit with the paths it changed against every parent
    — git's combined diff — and `--combined-all-paths` with the file's name
    at each parent; without them a merge lists nothing, and what it wrote
    itself, a revalidation among it, would go unseen. `--raw` gives each
    path's mode and object after the commit and at each parent, so whether a
    commit put a file back is read from the log, never asked of git again.
    `--date-order` keeps every parent after all of its children, so the log
    order the walks rely on is a topological one even under skewed clocks.
    `--root` lists the root commit's paths — and a shallow clone's boundary
    commit's, which git shows as a root — whatever `log.showRoot` says.
    """
    raw = run_git(
        root,
        "log",
        "-z",
        "--no-color",
        "--no-decorate",
        "--no-show-signature",
        "--date-order",
        "--root",
        _LOG_FORMAT,
        "--raw",
        "--no-abbrev",
        "-M",
        "-c",
        "--combined-all-paths",
        head,
        "--",
    ).stdout
    commits: list[Commit] = []
    for record in raw.decode("utf-8", "surrogateescape").split(_RECORD_START):
        if not record:
            continue
        fields = record.split("\0")
        sha, parents, author, date, subject = fields[:5]
        tokens = [token for token in fields[5:] if token]
        if tokens and tokens[0].startswith("\n"):
            tokens[0] = tokens[0][1:]
        commits.append(
            Commit(
                sha=sha,
                parents=tuple(parents.split()),
                author=author,
                date=datetime.fromisoformat(date),
                subject=subject,
                entries=tuple(_raw_entries(tokens)),
            )
        )
    return History(commits, shallow_commits(root))


def _raw_entries(tokens: Sequence[str]) -> list[DiffEntry]:
    """The entries of one commit in a NUL-separated `--raw` listing.

    A single commit's entry is `:<mode> <mode> <object> <object> <status>`
    and its path — two paths for a rename or copy; a merge's, under `-c
    --combined-all-paths`, starts with one colon per parent, gives a mode and
    an object per parent and for the merge, a status letter per parent, then
    the file's name at each parent and in the merge. A copy adds its new path
    and leaves the source alone, as `parse_name_status` reads it.
    """
    entries: list[DiffEntry] = []
    index = 0
    while index < len(tokens):
        meta = tokens[index]
        parents = len(meta) - len(meta.lstrip(":"))
        fields = meta[parents:].split(" ")
        if parents == 0:  # not a raw listing: read it as names and statuses
            return parse_name_status(tokens[index:])
        if parents > 1:
            entries.append(_merge_entry(fields, tokens[index + 1 : index + 2 + parents], parents))
            index += parents + 2
            continue
        old_mode, new_mode, old_obj, new_obj, code = fields[:5]
        letter = code[:1]
        before = (tree_entry(old_mode, old_obj),)
        after = tree_entry(new_mode, new_obj)
        if letter in ("R", "C"):
            old, new = tokens[index + 1], tokens[index + 2]
            index += 3
            if letter == "R":
                score = int(code[1:]) if code[1:].isdigit() else None
                entries.append(DiffEntry("R", new, old, score, after, before))
            else:
                entries.append(DiffEntry("A", new, None, None, after, (None,)))
            continue
        entries.append(DiffEntry(letter, tokens[index + 1], None, None, after, before))
        index += 2
    return entries


def _merge_entry(fields: Sequence[str], named: Sequence[str], parents: int) -> MergeEntry:
    """One path of a merge commit's combined raw listing (`MergeEntry`)."""
    modes = fields[: parents + 1]
    objects = fields[parents + 1 : 2 * parents + 2]
    letters = fields[2 * parents + 2]
    path = named[parents]
    sources = tuple(
        None if letter == "A" else name
        for letter, name in zip(letters, named[:parents], strict=True)
    )
    before = tuple(
        tree_entry(mode, obj) for mode, obj in zip(modes[:parents], objects[:parents], strict=True)
    )
    status, old_path = "M", None
    if all(source is None for source in sources):
        status = "A"
    elif set(letters) == {"D"}:
        status = "D"
    elif set(letters) == {"R"} and len(set(sources)) == 1:
        status, old_path = "R", sources[0]
    after = tree_entry(modes[parents], objects[parents])
    return MergeEntry(status, path, old_path, None, after, before, sources)


# --- the commits on the first-parent line ------------------------------------------


@dataclass(frozen=True)
class LineChange:
    """What one commit on the first-parent line that leads to the history's newest commit
    changed: a commit whose first parent this clone holds, with the paths it changed
    against that parent alone (COR-050 point 7; ADR-080 point 2).

    A commit with one parent is listed as the one log lists it. A merge is
    listed against its first parent, so what the side it merged brought in is
    what it changed, as the change check reads a pull request merged by a merge
    commit."""

    index: int  # the commit's position in the log
    entries: tuple[DiffEntry, ...]


def first_parent_changes(root: Path, history: History, count: int) -> tuple[LineChange, ...]:
    """The newest `count` commits on the first-parent line from the history's newest commit,
    newest first, each with what it changed (`LineChange`); fewer where the line holds
    fewer.

    The line ends at a commit whose first parent the clone does not hold: the
    root, or a shallow clone's cut, which the log lists as adding every file.
    Neither is counted, having no parent to be compared with (`cut_short` tells
    them apart). The merges on the line are read against their first parents in
    one `git diff-tree --stdin`; every other commit is read from the log, with no
    process started.
    """
    line: list[int] = []
    index: int | None = 0 if history.commits else None
    while index is not None and len(line) < count:
        parents = history.parent_positions[index]
        first = parents[0] if parents else None
        if first is None:
            break
        line.append(index)
        index = first
    merges = [i for i in line if len(history.commits[i].parents) > 1]
    against = _against_first_parents(root, history, merges) if merges else {}
    return tuple(LineChange(i, against.get(i, history.commits[i].entries)) for i in line)


def _against_first_parents(
    root: Path, history: History, merges: Sequence[int]
) -> dict[int, tuple[DiffEntry, ...]]:
    """Each merge's paths against its first parent alone, from one `git diff-tree --stdin`:
    one line `<merge> <first parent>` each, so the merge is compared with that parent as
    if it were its only one. The output gives each merge's id, then its raw entries."""
    shas = [history.commits[i].sha for i in merges]
    lines = "".join(
        f"{sha} {history.commits[i].parents[0]}\n" for sha, i in zip(shas, merges, strict=True)
    )
    raw = run_git(
        root,
        "diff-tree",
        "--stdin",
        "-r",
        "-z",
        "--raw",
        "--no-abbrev",
        "-M",
        stdin=lines.encode("ascii"),
    ).stdout
    tokens = [token for token in raw.decode("utf-8", "surrogateescape").split("\0") if token]
    by_sha: dict[str, tuple[DiffEntry, ...]] = {}
    at = 0
    while at < len(tokens):
        sha = tokens[at].strip()
        start = at = at + 1
        while at < len(tokens) and tokens[at].startswith(":"):
            letter = tokens[at].split(" ")[4][:1]
            at += 3 if letter in ("R", "C") else 2
        by_sha[sha] = tuple(_raw_entries(tokens[start:at]))
    return {i: by_sha.get(sha, ()) for sha, i in zip(shas, merges, strict=True)}


def cut_short(history: History, changes: Sequence[LineChange], count: int) -> bool:
    """Whether `changes`, the first-parent line `first_parent_changes` read for `count`,
    are fewer than `count` because the line ends at a shallow clone's cut: the clone
    lacks history that exists, where a line that ends at the root holds all there is."""
    if len(changes) >= count or not history.commits:
        return False
    stop = history.parent_positions[changes[-1].index][0] if changes else 0
    return stop is not None and history.is_cut(stop)


def shallow_commits(root: Path) -> frozenset[str]:
    """The commits at which a shallow clone is cut; empty for a full clone."""
    shallow = run_git(root, "rev-parse", "--is-shallow-repository").stdout.decode().strip()
    if shallow != "true":
        return frozenset()
    listed = run_git(root, "rev-parse", "--git-path", "shallow").stdout.decode().strip()
    path = Path(listed) if Path(listed).is_absolute() else root / listed
    try:
        return frozenset(line.strip() for line in path.read_text().splitlines() if line.strip())
    except OSError:
        return frozenset()


# --- what the walk finds -------------------------------------------------------


#: The marker of an artefact without `at`: its `friction` block, there or not (point 3).
BLOCK = object()


@dataclass(frozen=True)
class Carried:
    """Where a file first carried a value (`Walker.carried`).

    `points`: the log indices of the first carryings, newest first — the
    writes no other write is an ancestor of; empty where no listed version
    carries the value. `unreachable`: the file already carries it where a
    shallow clone's history is cut, so where it was first carried is beyond
    the clone. `cut`: the file's history reaches the cut, so a value first
    carried inside the clone is read as first carried there.
    """

    points: tuple[int, ...]
    unreachable: bool = False
    cut: bool = False


@dataclass(frozen=True)
class Deferred:
    """Where a deferral entry has its point (`Walker.deferral_point`).

    `point`: the log index of the deferral point, or `None` — none found, or
    beyond the clone. `unreachable`: the entry is already there where a
    shallow clone's history is cut. `cut`: the file's history reaches the
    cut, so an entry it held before the cut is not known.
    """

    point: int | None
    unreachable: bool = False
    cut: bool = False


@dataclass(frozen=True)
class Points:
    """What the walk back through one artefact's file found (COR-050 points 3 and 4)."""

    revalidations: tuple[int, ...]  # the revalidation points' log indices, newest first
    deferrals: tuple[tuple[Anchor, int | None], ...]  # each deferral's point, in written order
    moves: tuple[Version, ...]  # renames no revalidation point reaches, unanswered
    own_paths: frozenset[str]  # every name the file had: a change under one is never an anchor's
    unreachable: str | None  # which point the clone's history does not reach, when one
    cut: bool = False  # the file's history reaches a shallow clone's cut
    # For answers read from answer files, whether a live revalidation may reach each
    # deferral of `deferrals` — keeps it in its own entry, or read its file (COR-062 point
    # 5); `None` for answers read from the block, where ancestry alone decides (COR-050
    # point 4). An anchor may then have several deferrals, made apart.
    kept: tuple[bool, ...] | None = None

    @property
    def revalidation(self) -> int | None:
        """The newest revalidation point, or `None` when the clone does not reach one."""
        return self.revalidations[0] if self.revalidations else None

    def answering(self, history: History, anchor: Anchor) -> tuple[int, ...]:
        """The states `anchor` is measured from (COR-050 points 3 and 4): every revalidation
        point, and its deferral point where no revalidation reaches it — one kept through a
        revalidation answers nothing. Read from a block, a revalidation point reaches a
        deferral point by ancestry; read from answer files, ancestry is not enough: the
        revalidation must also keep the deferral or have read its file (`kept`, COR-062
        point 5), and each deferral of the anchor made apart adds its own point (COR-062
        point 7)."""
        if self.kept is None:
            deferral = dict(self.deferrals).get(anchor)
            if deferral is None or deferral in history.reached(self.revalidations):
                return self.revalidations
            return (*self.revalidations, deferral)
        reached = history.reached(self.revalidations)
        extra = [
            point
            for (deferred, point), kept in zip(self.deferrals, self.kept, strict=True)
            if deferred == anchor and point is not None and not (kept and point in reached)
        ]
        return tuple(dict.fromkeys((*self.revalidations, *extra)))


@dataclass(frozen=True)
class _Parsed:
    """The artefacts one version of a file holds: its document, and its entries by id."""

    document: Artefact | None
    entries: dict[str, Artefact]


@dataclass(frozen=True)
class _Bytes:
    """What the prefilter reads from one blob without parsing it."""

    stamps: frozenset[str]  # each time written in it, as the instant it denotes (`stamp`)
    block: bool  # it holds the block's key


def _data_of(raw: bytes) -> bytes:
    """The part of a version's bytes a time is sought in: its front matter, as
    `parse_artefacts` cuts it, since a body holds no artefact's data — so a long
    document's body is never scanned for times. The whole where no front matter is
    cut, or the bytes are not UTF-8 text, so a file whose data is held some other
    way is never passed over unread."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw
    front_matter, _body = split_front_matter(text)
    return raw if front_matter is None else front_matter.encode("utf-8")


def stamp(value: datetime) -> str:
    """An aware time as the prefilters compare one: the UTC instant, `YYYY-MM-DDTHH:MM:SS`."""
    return value.astimezone(UTC).strftime(_INSTANT)


@functools.lru_cache(maxsize=65536)
def _instant(fields: tuple[bytes, ...]) -> str | None:
    """The instant a time `_STAMP` read denotes, its fields given, as `stamp` writes one;
    `None` where they name no time (a thirteenth month, say). One written with no zone is
    read as UTC: it is never an aware `at`, so that reading errs only toward a parse."""
    year, month, day, hour, minute, second, sign, hours, minutes = fields
    try:
        instant = datetime(int(year), int(month), int(day), int(hour), int(minute), int(second))
    except ValueError:
        return None
    if sign:
        offset = timedelta(hours=int(hours), minutes=int(minutes or 0))
        instant = instant - offset if sign == b"+" else instant + offset
    return instant.strftime(_INSTANT)


def stamps_in(data: bytes) -> Counter[str]:
    """Each time `data` writes in a spelling YAML's timestamp grammar allows — `T`, `t` or
    whitespace between date and time, fields padded or not, a fraction, any zone — as the
    instant it denotes (`stamp`), counted: whatever spelling an `at` was typed in, the
    prefilters find it."""
    found: Counter[str] = Counter()
    for fields, count in Counter(_STAMP.findall(data)).items():
        instant = _instant(fields)
        if instant is not None:
            found[instant] += count
    return found


def reason_words(reason: str | None) -> tuple[str, ...]:
    """The words of a deferral's reason every text carrying it holds as written, unless it
    spells one by an escape, which writes a backslash (`Walker._may_carry_reason`): those
    in plain ASCII with no quote or backslash, so no quoted form hides one, and of at least
    `_SHORTEST_WORD` characters — each once, the longest first; none where none is."""
    if not reason:
        return ()
    words = {
        word
        for word in reason.split()
        if len(word) >= _SHORTEST_WORD and word.isascii() and not any(ch in word for ch in "\"'\\")
    }
    return tuple(sorted(words, key=lambda word: (-len(word), word)))


def carrier(value: Any) -> Callable[[Artefact | None], bool]:
    """Whether a version of an artefact carries the value a walk looks for: its parsed
    `at`, or, for `BLOCK`, its `friction` block (COR-050 point 3)."""
    if value is BLOCK:
        return lambda artefact: artefact is not None and artefact.has_friction_block
    return lambda artefact: artefact is not None and parsed_at(artefact) == value


class Walker:
    """Reads an artefact's earlier versions, each parsed once, and no more than needed."""

    def __init__(self, history: History, blobs: BlobReader) -> None:
        self.history = history
        self._blobs = blobs
        self._parsed: dict[tuple[str, str, SetAside], _Parsed] = {}
        self._bytes: dict[str, _Bytes] = {}
        self._recent: OrderedDict[str, bytes | None] = OrderedDict()
        self._added: dict[tuple[str, str | None], int | None] = {}
        self._held: dict[tuple[str, str], bool] = {}
        self._walking: str | None = None  # the file whose versions `_kept`, `_kept_data` hold
        self._kept: dict[str, bytes | None] = {}
        self._kept_data: dict[str, bytes] = {}

    # --- one version --------------------------------------------------------------

    def _read(self, obj: str) -> bytes | None:
        """The blob `obj` names: one kept for the walk of a collection file (`_kept`), else
        one of the last few read, so a prefilter and a parse read it once, else from git."""
        if obj in self._kept:
            return self._kept[obj]
        if obj in self._recent:
            self._recent.move_to_end(obj)
            return self._recent[obj]
        raw = self._blobs.read_object(obj)
        self._recent[obj] = raw
        if len(self._recent) > _RECENT:
            self._recent.popitem(last=False)
        return raw

    def _walk(self, path: str) -> None:
        """Start keeping the versions of the file at `path` (`_kept_read`, `_kept_data_read`),
        letting go of another file's: the walker holds one file's versions at most."""
        if path != self._walking:
            self._walking = path
            self._kept = {}
            self._kept_data = {}

    def _kept_read(self, obj: str) -> bytes | None:
        """The blob `obj` names, read from git once for the walk of its file (`_walk`) and
        kept by object id until the walker walks another."""
        if obj not in self._kept:
            self._kept[obj] = self._read(obj)
        return self._kept[obj]

    def _kept_data_read(self, obj: str) -> bytes:
        """The part of the blob `obj` names a parse reads data from (`_data_of`), read from
        git once for the walk of its file (`_walk`) and kept by object id until the walker
        walks another. Only that part is kept, so a long document's body is not."""
        found = self._kept_data.get(obj)
        if found is None:
            found = self._kept_data[obj] = _data_of(self._read(obj) or b"")
        return found

    def _scan(self, obj: str) -> _Bytes:
        found = self._bytes.get(obj)
        if found is None:
            raw = self._read(obj) or b""
            found = _Bytes(frozenset(stamps_in(_data_of(raw))), _BLOCK_KEY in raw)
            self._bytes[obj] = found
        return found

    def may_carry(self, state: TreeEntry | None, value: Any) -> bool:
        """Whether the blob of `state` could carry `value`: `False` only where the part of
        its bytes a parse reads data from holds no spelling of it (`stamps_in`,
        `_data_of`), so it is never parsed to find out."""
        if state is None or state[0] in (LINK_MODE, _GITLINK_MODE):
            return False
        if value is BLOCK:
            return self._scan(state[1]).block
        if isinstance(value, datetime) and value.tzinfo is not None:
            return stamp(value) in self._scan(state[1]).stamps
        return True  # a value no prefilter reads: parse to tell

    def holds(self, state: TreeEntry | None, words: Sequence[str]) -> bool:
        """Whether the blob of `state` holds every one of `words` — any blob does where
        there are none."""
        return self._holds(state, words, self._read)

    def _holds(
        self,
        state: TreeEntry | None,
        words: Sequence[str],
        read: Callable[[str], bytes | None],
    ) -> bool:
        """`holds`, the blob's bytes given by `read`."""
        if state is None or state[0] in (LINK_MODE, _GITLINK_MODE):
            return False
        if not words:
            return True
        raw = read(state[1]) or b""
        return all(word.encode() in raw for word in words)

    def _may_carry_reason(self, state: TreeEntry | None, words: Sequence[str]) -> bool:
        """Whether the blob of `state` could carry a deferral whose reason has `words`
        (`reason_words`): `False` only where the part of its bytes a parse reads data from
        (`_data_of`) lacks one of them and writes no backslash, so no escape in it spells
        one otherwise. That part is kept for the walk of its file (`_kept_data_read`), so
        each version is read from git once however many deferrals of the file are walked."""
        if state is None or state[0] in (LINK_MODE, _GITLINK_MODE):
            return False
        if not words:
            return True
        data = self._kept_data_read(state[1])
        return b"\\" in data or all(word.encode() in data for word in words)

    def artefact_in(self, state: TreeEntry | None, path: str, like: Artefact) -> Artefact | None:
        """`like` as the blob of `state` holds it at `path`: the document, or the entry under
        the same id — read by the same rule as the present (`parse_artefacts`). It carries
        `like`'s derived links (`Artefact.aside`), so an earlier version is read under the
        later state's, as every comparison reads both (COR-050 point 5)."""
        if state is None or state[0] in (LINK_MODE, _GITLINK_MODE):
            return None
        key = (state[1], path, like.aside)
        found = self._parsed.get(key)
        if found is None:
            raw = self._read(state[1])
            artefacts: list[Artefact] = []
            if raw is not None:
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    text = None
                if text is not None:
                    artefacts, _reason = parse_artefacts(
                        path, like.place, text, rule_set=like.rule_set
                    )
                    artefacts = [replace(a, aside=like.aside) for a in artefacts]
            document = next((a for a in artefacts if a.kind is ArtefactKind.DOCUMENT), None)
            entries: dict[str, Artefact] = {}
            for artefact in artefacts:
                if artefact.kind is ArtefactKind.ENTRY:
                    entries.setdefault(artefact.id, artefact)
            found = self._parsed[key] = _Parsed(document, entries)
        if like.kind is ArtefactKind.DOCUMENT:
            return found.document
        return found.entries.get(like.id)

    def same_at(self, version: Version, artefact: Artefact) -> Artefact | None:
        """`artefact` as it was at `version`: the document, or the entry under the same id."""
        return self.artefact_in(self._after(version), version.path, artefact)

    def same_in_parents(self, version: Version, artefact: Artefact) -> tuple[Artefact | None, ...]:
        """`artefact` as the file stood at each parent of `version`'s commit, in parent order.

        Those are the states `git log` diffed the version against, each read
        under the file's name at that parent; `None` where a parent has no
        such file, and a root's one `None`.
        """
        return tuple(
            None if source is None else self.artefact_in(state, source, artefact)
            for state, source in version.parents()
        )

    def _after(self, version: Version) -> TreeEntry | None:
        return version.entry.after

    # --- where the artefact starts ------------------------------------------------

    def added(self, like: Artefact) -> int | None:
        """Where the artefact `like` names was last added (COR-050 point 3): the log index
        of the newest version of its file that holds it where no parent's file does. For a
        document, that is where its file was last added (`History.versions`). For a
        collection entry, it is where the entry was last added to its file, so an entry
        removed and added back starts again there. `None` where no commit of this history
        touches its file.

        A parent is read from its bytes, as `_entry_gone` reads one: a blob that holds the
        entry's id is taken to hold the entry, which errs toward reading the history further
        back. One that writes the id only in an escaped spelling, which YAML allows in a key,
        is taken to hold none, so its child may read as the add. A merge that took the file
        whole from a side adds nothing, as it is
        no version of the file, so an entry a line of work removed where the merge kept it
        keeps its start.

        Each version of a collection file is read from git once while the walker seeks its
        entries' starts, however many it seeks: kept by object id until it seeks those of
        another file (`_walk`). So the walker holds one file's versions at most, and a file
        it comes back to is read again."""
        key = (like.path, like.id if like.kind is ArtefactKind.ENTRY else None)
        if key in self._added:
            return self._added[key]
        versions = list(self.history.versions(like.path))
        found = versions[-1].index if versions else None
        if like.kind is ArtefactKind.ENTRY:
            self._walk(like.path)
            for version in versions:
                if any(self._holds_id(state, like.id) for state, _name in version.parents()):
                    continue
                if self._holds_id(self._after(version), like.id) and (
                    self.same_at(version, like) is not None
                ):
                    found = version.index
                    break
        self._added[key] = found
        return found

    def _holds_id(self, state: TreeEntry | None, entry_id: str) -> bool:
        """Whether the blob of `state` holds `entry_id` (`holds`), asked once per blob and id,
        the blob read from git once for the walk of its file (`_kept_read`)."""
        if state is None:
            return False
        key = (state[1], entry_id)
        found = self._held.get(key)
        if found is None:
            found = self._held[key] = self._holds(state, (entry_id,), self._kept_read)
        return found

    # --- the revalidation point ---------------------------------------------------

    def carried(self, like: Artefact, value: Any) -> Carried:
        """Where the file of `like` first carried `value` — a parsed `at`, or `BLOCK` —
        for the artefact `like` names (COR-050 point 3; see the module docstring).

        The walk goes back to where the file was last added; for a collection
        entry, where a write has an earlier carrying of the value among its
        ancestors, back to where the entry was last added to the file, so a
        value it carried before it was removed and restored is no earlier
        carrying.
        """
        found = self.block_writes(like, value)
        if found.unreachable:
            return found
        return self.first_carried(like, found.points, cut=found.cut)

    def block_writes(self, like: Artefact, value: Any) -> Carried:
        """Every write of `value` in the file of `like`, newest first, as `Carried.points`:
        each version that carries it where no parent of its commit did, read in the
        artefact's own block alone (`carried` keeps the first of them). The answer reader
        adds the writes in answer files to these, for a value's point across homes
        (`answer_files`, COR-062 point 6)."""
        holds_value = carrier(value)

        def carries(state: TreeEntry | None, path: str | None) -> bool:
            if path is None or not self.may_carry(state, value):
                return False
            return holds_value(self.artefact_in(state, path, like))

        writes: list[int] = []
        cut = False
        for version in self.history.versions(like.path):
            at_cut = self.history.is_cut(version.index)
            here = carries(self._after(version), version.path)
            if at_cut:
                # Listed as added, its parent beyond the clone: what came before cannot be told.
                if here:
                    return Carried((), unreachable=True, cut=True)
                cut = True
                break
            if here and not any(carries(state, source) for state, source in version.parents()):
                writes.append(version.index)
        return Carried(tuple(writes), cut=cut)

    def first_carried(self, like: Artefact, writes: Sequence[int], *, cut: bool = False) -> Carried:
        """The points among `writes` of a value for `like`: the writes no other write is
        an ancestor of — for a collection entry, none from before where the entry was
        last added to its file (`carried`)."""
        writes = sorted(set(writes))
        points = self.first(writes)
        if like.kind is ArtefactKind.ENTRY and len(points) < len(writes):
            versions = list(self.history.versions(like.path))
            gone = self._entry_gone(versions, like, writes[0])
            if gone is not None:
                before = self.history.ancestors(gone)
                points = self.first([w for w in writes if w not in before])
        return Carried(tuple(points), cut=cut)

    def first(self, writes: Sequence[int]) -> list[int]:
        """Of `writes`, those no other write is an ancestor of, newest first."""
        return sorted(
            w for w in writes if not any(o != w and o in self.history.ancestors(w) for o in writes)
        )

    def _entry_gone(self, versions: Sequence[Version], like: Artefact, newest: int) -> int | None:
        """The newest version among the ancestors of the write at `newest` that holds no
        entry under the id `like` names — where the entry was last absent from its file
        before it was added again — or `None`. Read by ancestry, so a side line that
        dropped the entry and was merged later is no such place; and from the bytes
        alone: a version whose blob does not hold the id holds no such entry, and one that
        holds it is taken to hold the entry, which errs only toward reading a value as
        carried before."""
        reached = self.history.ancestors(newest)
        for version in versions:
            if (
                version.index != newest
                and version.index in reached
                and not self.holds(self._after(version), (like.id,))
            ):
                return version.index
        return None

    # --- the deferral point -------------------------------------------------------

    def deferral_point(self, like: Artefact, anchor: Anchor, reason: str | None = None) -> Deferred:
        """The deferral point of the entry on `anchor` in the file of `like` (COR-050 point 4;
        see the module docstring).

        Without `reason`, the entry the newest version carries. With `reason`
        — an entry this history does not hold yet, put back on top of it — the
        point of the entry it puts back: `Deferred(None)` where no version
        carries an entry on `anchor` with that reason, so it puts nothing back.
        A version is parsed to tell only where it may carry that reason
        (`_may_carry_reason`).
        """
        versions = list(self.history.versions(like.path))
        cut = bool(versions) and self.history.is_cut(versions[-1].index)
        self._walk(like.path)

        def present(state: TreeEntry | None, path: str | None) -> bool:
            if path is None or state is None:
                return False
            found = self.artefact_in(state, path, like)
            return found is not None and any(d.anchor == anchor for d in found.deferrals)

        def carrying(state: TreeEntry | None, path: str, wanted: str | None) -> bool:
            if not self._may_carry_reason(state, reason_words(wanted)):
                return False
            found = self.artefact_in(state, path, like)
            return found is not None and any(
                d.anchor == anchor and entry_reason(found, d) == wanted for d in found.deferrals
            )

        def introduction(within: frozenset[int] | None) -> int | None:
            """The newest version introducing the entry, among `within` where given; `-1`
            where the stretch reaches the cut."""
            for version in versions:
                if within is not None and version.index not in within:
                    continue
                if not present(self._after(version), version.path):
                    continue
                if self.history.is_cut(version.index):
                    return -1
                if not any(present(state, source) for state, source in version.parents()):
                    return version.index
            return None

        def newest_carrying(
            within: frozenset[int] | None, wanted: str | None, but: int
        ) -> int | None:
            for version in versions:
                if version.index == but or (within is not None and version.index not in within):
                    continue
                if carrying(self._after(version), version.path, wanted):
                    return version.index
            return None

        if reason is None:
            start = introduction(None)
        else:
            held = newest_carrying(None, reason, -1)
            if held is None:
                return Deferred(None, cut=cut)
            start = introduction(self.history.ancestors(held))
        while True:
            if start is None:
                return Deferred(None, cut=cut)
            if start == -1:
                return Deferred(None, unreachable=True, cut=True)
            at = next(v for v in versions if v.index == start)
            here = self.artefact_in(self._after(at), at.path, like)
            wanted = (
                next(
                    (entry_reason(here, d) for d in here.deferrals if d.anchor == anchor),
                    None,
                )
                if here is not None
                else None
            )
            held = newest_carrying(self.history.ancestors(start), wanted, start)
            if held is None:
                return Deferred(start, cut=cut)
            start = introduction(self.history.ancestors(held))

    # --- both, for one artefact ---------------------------------------------------

    def unwalked(
        self, artefact: Artefact, deferrals: tuple[tuple[Anchor, int | None], ...]
    ) -> Points:
        """The points of an artefact whose file no commit of this clone touches: none."""
        return Points(
            (),
            deferrals,
            (),
            frozenset({artefact.path}),
            "the commit that added its file (none in this clone touches it)",
        )

    def walked(
        self,
        artefact: Artefact,
        revalidations: tuple[int, ...],
        deferrals: tuple[tuple[Anchor, int | None], ...],
        *,
        unreachable: str | None,
        cut: bool,
        kept: tuple[bool, ...] | None = None,
    ) -> Points:
        """`Points` from the points found, with the file's names and the renames no
        revalidation point reaches (`Points.moves`) read from its history."""
        own: set[str] = {artefact.path}
        renames: list[Version] = []
        for version in self.history.versions(artefact.path):
            own.add(version.path)
            own.update(source for source in version.sources if source is not None)
            if version.entry.status == "R":
                renames.append(version)
        moves: tuple[Version, ...] = ()
        if revalidations:
            reached = self.history.reached(revalidations)
            moves = tuple(v for v in renames if v.index not in reached)
        return Points(
            revalidations=revalidations,
            deferrals=deferrals,
            moves=moves,
            own_paths=frozenset(own),
            unreachable=unreachable,
            cut=cut,
            kept=kept,
        )


def changed(
    value: Callable[[Artefact | None], Any],
    here: Artefact | None,
    parents: Sequence[Artefact | None],
) -> bool:
    """Whether a commit changed `value`: it differs from its value at every parent of the commit.

    One parent for a single commit. A merge commit changed it only when it
    wrote a value no parent had — one kept from a side is that side's change.
    """
    now = value(here)
    return all(value(parent) != now for parent in parents)


# --- whether a part of an anchor differs, and since when -------------------------

# A state an anchor is judged against: a commit's log index, or a reading of one.
_State = TypeVar("_State")


def differs(later: TreeEntry | None, earlier: TreeEntry | None) -> bool:
    """Whether a file differs between two states: there in one and not the other, or with
    another mode or object (COR-050 point 5) — so an edit put back is no difference."""
    return later != earlier


def changed_since(states: Iterable[_State], differs_from: Callable[[_State], bool]) -> bool:
    """Whether an anchor has changed since the states that answer it (COR-050 points 3 to
    5): only where what it stands on differs, as a whole, from what it stood on at every
    one of them — at each, some part of it differs, never necessarily the same part.

    The one rule both checks judge an anchor with several answering states by: the
    change check, the points of an `at` a change writes back (and a deferral's point
    no revalidation point reaches); the whole-repository check, every answering state.
    `differs_from` says whether what the anchor stands on now differs from a state.
    """
    return all(differs_from(state) for state in states)


def file_entry(_path: str, entry: TreeEntry | None) -> TreeEntry | None:
    """A file's part as `line_changes` reads it by default: its entry, mode and object."""
    return entry


def line_changes(
    history: History,
    state: int,
    start: int,
    path: str,
    read: Callable[[str, str], TreeEntry | None],
    value: Callable[[str, TreeEntry | None], Any] = file_entry,
    *,
    then: Any,
    renames: bool = False,
) -> dict[int, Any]:
    """The changes to a part after the answering state at `state`, on the lines that carry
    it to the commit at `start` where its file is at `path` (COR-050 point 9): each
    commit that changed the part, with the part there, oldest last.

    The part is `value` of its file at a commit — by default the file's entry —
    and `then` is the part at the state. `read` gives a file's entry at a commit
    from its trees. With `renames` the file is followed across renames;
    otherwise the part is what the one path holds.

    From `start` the lines lead from each commit to the parents holding the part as
    it does — from a commit that changed it, a part differing from it at every
    parent, to all of them — down to what the state reaches. An edit a merge
    discarded by taking the part whole from another parent is on no line, so it
    never dates the debt. A merge that took the part whole from one side is a
    change itself where it descends from the state, and what it took came down
    from the state's history unchanged and differs from `then`: it brought back
    what the part was before the state — `-s ours`, or a conflict resolved to one
    parent — though git's combined diff, listing only what differs from every
    parent, does not list it. A merge the state does not reach it from brought
    nothing back to a line the state is on. Where no merge lies between the
    state and `start`, the commits between are one line, read from the listing
    alone.

    Where the part at `start` differs from `then` there is always a change. Where
    the lines end outside the state's history at a commit that does not hold the
    file — a root of an unrelated history, or a shallow clone's cut on a side
    line — none of the above may be found; then the change is the newest merge on
    them that took the part whole from one side and descends from the state,
    else the state's own commit.
    """
    covered = history.ancestors(state)
    if history.merged(state, start):
        changes, took = _walked_changes(
            history, state, covered, start, path, read, value, then=then, renames=renames
        )
    else:
        changes = _listed_changes(history, covered, start, path, read, value, renames=renames)
        took = {}
    if changes or value(path, read(history.commits[start].sha, path)) == then:
        return changes
    descends = history.descendants(state)
    newest = min((index for index in took if index in descends), default=None)
    return {state: then} if newest is None else {newest: took[newest]}


def files_line_changes(
    history: History,
    state: int,
    start: int,
    thens: Mapping[str, TreeEntry | None],
    read: Callable[[str, str], TreeEntry | None],
    differing: Callable[[str, str, frozenset[str]], frozenset[str]],
) -> dict[str, dict[int, TreeEntry | None]]:
    """`line_changes` for several files at once, each part a file's entry under its one
    path, never followed across renames, and `thens` each one's entry at the state: the
    changes of each, read in one walk of the lines that carry them all.

    The files go down the lines together, each commit carrying those whose lines
    reach it: one with one parent leads them all to it, the files it touched being
    its changes; a merge leads each to the parents holding it as the merge does —
    `differing` gives, of the paths in some folders, those two commits hold
    otherwise — and a file it lists, or holds otherwise than every parent, to all
    of them. File by file the rules are `line_changes`'s, so is what it returns.
    """
    if not history.merged(state, start):
        return {
            rel: line_changes(history, state, start, rel, read, then=then)
            for rel, then in thens.items()
        }
    covered = history.ancestors(state)
    walk = _FilesWalk(history, covered, frozenset(thens), differing)
    walk.run(start)
    sha = history.commits[start].sha
    descends: frozenset[int] | None = None
    found: dict[str, dict[int, TreeEntry | None]] = {}
    for rel, then in thens.items():
        changes = {index: walk.entry_at(index, rel, read) for index in walk.wrote.get(rel, ())}
        took = walk.took.get(rel, [])
        candidates = [index for index in took if walk.entry_at(index, rel, read) != then]
        if candidates:
            unchanged = walk.unchanged(rel, candidates)
            if any(unchanged[index] for index in candidates):
                descends = history.descendants(state) if descends is None else descends
                changes.update(
                    (index, walk.entry_at(index, rel, read))
                    for index in candidates
                    if unchanged[index] and index in descends
                )
        if not changes and read(sha, rel) != then:
            descends = history.descendants(state) if descends is None else descends
            newest = min((index for index in took if index in descends), default=None)
            changes = (
                {state: then} if newest is None else {newest: walk.entry_at(newest, rel, read)}
            )
        found[rel] = dict(sorted(changes.items()))
    return found


class _FilesWalk:
    """The lines that carry several files from a commit down to what a state reaches, all
    walked at once (`files_line_changes`): by file, the commits that changed it and the
    merges that took it whole from one side, and what each commit leads each file to."""

    def __init__(
        self,
        history: History,
        covered: frozenset[int],
        files: frozenset[str],
        differing: Callable[[str, str, frozenset[str]], frozenset[str]],
    ) -> None:
        self.history = history
        self.covered = covered
        self.files = files
        self.folders = frozenset(rel.rpartition("/")[0] for rel in files)
        self.differing = differing
        self.wrote: dict[str, list[int]] = {}  # commits whose file differs from every parent's
        self.took: dict[str, list[int]] = {}  # merges some parents hold the file as, another not
        self._cut: dict[tuple[int, int], frozenset[str]] = {}  # files a merge leads not to a parent
        self._entries: dict[tuple[int, str], TreeEntry | None] = {}

    def run(self, start: int) -> None:
        history = self.history
        parents_at, children = history.parent_positions, history.child_counts
        carried: dict[int, frozenset[str]] = {start: self.files}
        pending = [start]
        while pending:
            index = heapq.heappop(pending)
            files = carried.pop(index)
            while True:
                parents = parents_at[index]
                touched = files & history.listed(index)
                if len(parents) > 1:
                    self._merge(index, files, touched, carried, pending)
                    break
                if touched:
                    self._changes(index, touched)  # one parent, or a root or cut adding it
                if not parents or parents[0] is None or parents[0] in self.covered:
                    break
                parent = parents[0]
                if children[parent] > 1:  # read once every line leading to it is in
                    _carry(carried, pending, parent, files)
                    break
                index = parent

    def _merge(
        self,
        index: int,
        files: frozenset[str],
        listed: frozenset[str],
        carried: dict[int, frozenset[str]],
        pending: list[int],
    ) -> None:
        commit = self.history.commits[index]
        rest = files - listed
        differ = [
            self.differing(commit.sha, parent, self.folders) & rest for parent in commit.parents
        ]
        every = differ[0].intersection(*differ[1:])
        some = differ[0].union(*differ[1:]) - every
        self._changes(index, listed | every)
        for rel in some:
            self.took.setdefault(rel, []).append(index)
        for k, parent in enumerate(self.history.parent_positions[index]):
            cut = differ[k] & some
            if cut:
                self._cut[index, k] = cut
            if parent is not None and parent not in self.covered and files - cut:
                _carry(carried, pending, parent, files - cut)

    def _changes(self, index: int, files: frozenset[str]) -> None:
        for rel in files:
            self.wrote.setdefault(rel, []).append(index)

    def entry_at(
        self, index: int, rel: str, read: Callable[[str, str], TreeEntry | None]
    ) -> TreeEntry | None:
        """The file's entry at the commit at `index`: from the listing where it touched the
        file, else from its tree."""
        key = (index, rel)
        if key not in self._entries:
            listed = self.history.touching(index, rel)
            if listed is None:
                found = read(self.history.commits[index].sha, rel)
            else:
                found = listed.after if listed.path == rel else None
            self._entries[key] = found
        return self._entries[key]

    def unchanged(self, rel: str, commits: Iterable[int]) -> dict[int, bool]:
        """Whether the file came down to each of `commits` from the state's history
        unchanged (`_unchanged`), along the parents each commit leads it to."""
        followed: dict[int, tuple[int | None, ...]] = {}
        wrote = set(self.wrote.get(rel, ()))
        commits = list(commits)
        pending = list(commits)
        while pending:
            index = pending.pop()
            if index in followed:
                continue
            leads = tuple(
                None if parent is None or parent in self.covered else parent
                for k, parent in enumerate(self.history.parent_positions[index])
                if rel not in self._cut.get((index, k), ())
            )
            followed[index] = leads
            if index not in wrote:
                pending.extend(lead for lead in leads if lead is not None)
        return _unchanged(followed, wrote, commits)


def _carry(
    carried: dict[int, frozenset[str]], pending: list[int], index: int, files: frozenset[str]
) -> None:
    """Lead `files` to the commit at `index`: queued to read with the files every other line
    leads to it."""
    held = carried.get(index)
    if held is None:
        carried[index] = files
        heapq.heappush(pending, index)
    elif not files <= held:
        carried[index] = held | files


def _walked_changes(
    history: History,
    state: int,
    covered: frozenset[int],
    start: int,
    path: str,
    read: Callable[[str, str], TreeEntry | None],
    value: Callable[[str, TreeEntry | None], Any],
    *,
    then: Any,
    renames: bool,
) -> tuple[dict[int, Any], dict[int, Any]]:
    """`line_changes` where a merge lies between the state and `start`: the changes on the
    lines, and every merge on them that took the part whole from one side — each with
    the part there.

    The lines are walked from `start`, newest first. A commit with one parent that
    did not touch the file holds it as that parent does, so a stretch of them is
    followed down at once (`_down_the_stretch`); at any other commit the file at
    each parent is read (`_parents_of`).
    """
    names = history.names(path) if renames else ()
    entry = read(history.commits[start].sha, path)
    held: dict[int, tuple[str, TreeEntry | None, Any]] = {start: (path, entry, value(path, entry))}
    followed: dict[int, tuple[int | None, ...]] = {}  # the parents each leads to; `None`: covered
    wrote: set[int] = set()  # commits whose part differs from it at every parent
    took: set[int] = set()  # merges whose part some parents hold and another does not
    pending = [start]
    while pending:
        index = _down_the_stretch(history, covered, held, followed, heapq.heappop(pending))
        if index is None:
            continue
        name, entry, here = held[index]
        steps = _parents_of(history, index, name, entry, read, renames=renames, names=names)
        values = [
            here if (source, there) == (name, entry) else value(source, there)
            for _sha, source, there in steps
        ]
        same = [k for k, there in enumerate(values) if there == here]
        if not steps:
            if history.touching(index, name) is not None:
                wrote.add(index)  # a root, or a shallow clone's boundary, adding the file
        elif not same:
            wrote.add(index)
            same = list(range(len(steps)))
        elif len(same) < len(steps):
            took.add(index)
        leads: list[int | None] = []
        for k in same:
            sha, source, there = steps[k]
            position = history.position(sha)
            if position is None or position in covered:
                leads.append(None)
                continue
            leads.append(position)
            if position not in held:
                held[position] = (source, there, values[k])
                heapq.heappush(pending, position)
        followed[index] = tuple(leads)
    candidates = [index for index in sorted(took) if held[index][2] != then]
    unchanged = _unchanged(followed, wrote, candidates)
    descends = (
        history.descendants(state) if any(unchanged[i] for i in candidates) else frozenset[int]()
    )
    brought_back = {index for index in candidates if unchanged[index] and index in descends}
    changes = {index: held[index][2] for index in sorted(wrote | brought_back)}
    return changes, {index: held[index][2] for index in took}


def _down_the_stretch(
    history: History,
    covered: frozenset[int],
    held: dict[int, tuple[str, TreeEntry | None, Any]],
    followed: dict[int, tuple[int | None, ...]],
    index: int,
) -> int | None:
    """From the commit at `index` on a line, down through each commit with one parent that
    did not touch the part's file — it holds the part as its parent does — to the first
    commit that is not one: returned, or `None` where the stretch ends in what the state
    reaches or at a commit already on a line."""
    here = held[index]
    name = here[0]
    parents_at = history.parent_positions
    while True:
        parents = parents_at[index]
        if len(parents) != 1 or history.touching(index, name) is not None:
            return index
        parent = parents[0]
        if parent is None or parent in covered:
            followed[index] = (None,)
            return None
        followed[index] = (parent,)
        if parent in held:
            return None
        held[parent] = here
        index = parent


def _unchanged(
    followed: Mapping[int, Sequence[int | None]], wrote: set[int], commits: Iterable[int]
) -> dict[int, bool]:
    """Whether the part came down to each of `commits` from the state's history unchanged:
    some line from it leads to what the state reaches through no commit that changed the
    part (`followed`, `wrote`) — read for every commit on the way, each once."""
    found: dict[int, bool] = {}
    for commit in commits:
        stack = [commit]
        while stack:
            index = stack[-1]
            if index in found:
                stack.pop()
            elif index in wrote:
                found[index] = False
                stack.pop()
            elif any(lead is None or found.get(lead) for lead in followed[index]):
                found[index] = True
                stack.pop()
            else:
                unread = [
                    lead for lead in followed[index] if lead is not None and lead not in found
                ]
                if unread:
                    stack.extend(unread)
                else:
                    found[index] = False
                    stack.pop()
    return found


def _parents_of(
    history: History,
    index: int,
    name: str,
    entry: TreeEntry | None,
    read: Callable[[str, str], TreeEntry | None],
    *,
    renames: bool,
    names: Sequence[str] = (),
) -> list[tuple[str, str, TreeEntry | None]]:
    """The file at `name` in the commit at `index`, whose entry there is `entry`, as each
    parent holds it: the parent, the file's name there and its entry — from the listing
    where the commit touched the file; from the parent's tree where a merge did not,
    followed across renames under the file's name there, `name` or the first of its
    other `names` the parent holds; and `entry` itself for the one parent of a commit
    that did not. Without `renames`, a parent holding the file only under another name
    holds nothing at `name`."""
    parents = history.commits[index].parents
    listed = history.touching(index, name)
    if listed is None:
        if len(parents) > 1:
            return [(parent, *_held(read, parent, (name, *names))) for parent in parents]
        return [(parent, name, entry) for parent in parents]
    sources = Version(index, listed.path, listed).sources
    steps: list[tuple[str, str, TreeEntry | None]] = []
    for k, parent in enumerate(parents):
        source = sources[k] if k < len(sources) else None
        if source is None:
            there = None
        elif listed.raw:
            there = listed.before[k] if k < len(listed.before) else None
        else:
            there = read(parent, source)
        if renames:
            steps.append((parent, source or name, there))
        else:
            steps.append((parent, name, there if source == name else None))
    return steps


def _held(
    read: Callable[[str, str], TreeEntry | None], commit: str, names: Sequence[str]
) -> tuple[str, TreeEntry | None]:
    """The file at `commit` under the first of its `names` the commit holds, with that
    name; under the first name, with no entry, where it holds none of them."""
    for name in names:
        entry = read(commit, name)
        if entry is not None:
            return name, entry
    return names[0], None


def _listed_changes(
    history: History,
    covered: frozenset[int],
    start: int,
    path: str,
    read: Callable[[str, str], TreeEntry | None],
    value: Callable[[str, TreeEntry | None], Any],
    *,
    renames: bool,
) -> dict[int, Any]:
    """`line_changes` where no merge lies between the state and `start`: the commits
    between are one line, and each the listing names for the file changed the part
    where the part differs from it at the commit's parent."""
    reached = history.ancestors(start)
    seen: set[int] = set()
    changes: dict[int, Any] = {}
    for name in history.names(path) if renames else (path,):
        for index in history.touched(name):
            if index in covered or index not in reached or index in seen:
                continue
            listed = history.touching(index, name)
            if listed is None or (renames and listed.path != name):
                continue  # followed across renames, a file moved away is read under its new name
            seen.add(index)
            here = value(name, listed.after if listed.path == name else None)
            steps = _parents_of(history, index, name, None, read, renames=renames)
            if all(value(source, there) != here for _sha, source, there in steps):
                changes[index] = here
    return dict(sorted(changes.items()))


def origin(history: History, changes: Mapping[int, Any], then: Any) -> int | None:
    """Where a change to one part of what an anchor stands on originates, measured from
    one answering state (COR-050 point 9).

    `changes`: the commits after that state that changed the part on the lines
    that carry it to the later state (`line_changes`), with the part there;
    `then`: the part as it stood at that state. A change that leaves the part as
    `then` puts it back. The origin is the oldest change that does not put it
    back and that no put-back descends from — the oldest change still standing —
    else the newest change; `None` where there is none. Order among commits that
    do not descend from one another only dates the debt.
    """
    commits = sorted(changes)
    if not commits:
        return None
    put_back = [c for c in commits if changes[c] == then]
    standing = [
        c
        for c in commits
        if c not in put_back and not any(c in history.ancestors(r) for r in put_back)
    ]
    return max(standing) if standing else commits[0]


__all__ = [
    "BLOCK",
    "Carried",
    "Commit",
    "Deferred",
    "History",
    "LineChange",
    "MergeEntry",
    "Points",
    "Version",
    "Walker",
    "carrier",
    "changed",
    "changed_since",
    "cut_short",
    "differs",
    "file_entry",
    "files_line_changes",
    "first_parent_changes",
    "line_changes",
    "origin",
    "read_history",
    "reason_words",
    "shallow_commits",
    "stamp",
    "stamps_in",
]
